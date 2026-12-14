from __future__ import annotations

import calendar
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from canned import Canned
from ui.modal import PollModal
from util import EventHandlerType, admin_check, ephemeral

if TYPE_CHECKING:
    from bot import Bot


class PollCog(commands.Cog):
    def __init__(self, bot: Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        # Load event handlers
        _handlers: dict[EventHandlerType, str] = {
            self._handle_raw_message_delete: "raw_message_delete",
            self._handle_raw_poll_vote_add: "raw_poll_vote_add",
            self._handle_raw_poll_vote_remove: "raw_poll_vote_remove",
        }
        for coro, event in _handlers.items():
            self.bot.add_listener(coro, f"on_{event}")

        # Create tasks to prune dead db entries on startup
        self.bot.loop.create_task(self._prune_db())

        self.bot.logger.info("[PollCog] Successfully loaded")

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return isinstance(interaction.channel, discord.TextChannel)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(
                Canned.APP_COMMAND_CHANNEL_TYPE_ERR, **ephemeral()
            )

    async def _prune_db(self) -> None:
        # Wait until cache is populated
        await self.bot.wait_until_ready()

        # Prune dead entries in poll and poll_threads tables
        poll_entries = await self.bot.db.get_all_poll_entries()
        for message_id, channel_id, _, _ in poll_entries:
            # Check message cache first
            if discord.utils.get(self.bot.cached_messages, id=message_id) is not None:
                continue

            # Try to get message and prune associated db entries if the
            # message could not be found
            partial_channel = self.bot.get_partial_messageable(channel_id)
            message = partial_channel.get_partial_message(message_id)

            try:
                await message.fetch()
            except (discord.NotFound, discord.Forbidden):
                await self.bot.db.remove_poll_entry(message_id)
                await self.bot.db.remove_poll_threads_entry(message_id)

    async def _handle_raw_message_delete(
        self, payload: discord.RawMessageDeleteEvent
    ) -> None:
        # Only handle events dispatched from within a guild
        if payload.guild_id is None:
            return

        # Execute delete in polls or poll_threads table even if
        # message_id doesn't exist in the db (will do nothing)
        await self.bot.db.remove_poll_entry(payload.message_id)
        await self.bot.db.remove_poll_threads_entry(payload.message_id)

    async def _handle_raw_poll_vote_add(
        self, payload: discord.RawPollVoteActionEvent
    ) -> None:
        # Only handle events dispatched from within a guild
        if payload.guild_id is None:
            return

        # Check if the poll is one that the bot created
        entry = await self.bot.db.get_poll_entry(payload.message_id)
        if entry is None:
            return

        (_, _, thread_spawn_channel_id) = entry

        # Check if a thread has already been created for the provided answer
        #   - If it has been created, add member to the existing thread
        #   - If not, keep going
        thread_channel_id = await self.bot.db.get_poll_threads_channel_id(
            payload.answer_id,
            payload.message_id,
        )
        if thread_channel_id is not None:
            thread_channel = self.bot.get_channel(thread_channel_id)
            if not isinstance(thread_channel, discord.Thread):
                return

            # Get member to add
            member = thread_channel.guild.get_member(payload.user_id)
            if member is None:
                return

            # Add the member to the thread
            try:
                await thread_channel.add_user(member)
            except discord.Forbidden:
                pass

        # Get the text channel the poll is located in
        channel = self.bot.get_channel(payload.channel_id)
        if not isinstance(channel, discord.TextChannel):
            return

        # Try to get the message the poll is on
        try:
            message = await channel.fetch_message(payload.message_id)
        except (discord.NotFound, discord.Forbidden):
            return

        # Get the poll from the message
        poll = message.poll
        if poll is None:
            return

        # Get the poll answer the event corresponds to
        answer = poll.get_answer(payload.answer_id)
        if answer is None:
            return

        # Check if the answer that just got a vote added has reached the
        # threshold of 10 users to create a separate thread
        if answer.vote_count < 10:
            return

        # Get the channel to spawn the thread in
        thread_spawn_channel = channel.guild.get_channel(thread_spawn_channel_id)
        if not isinstance(thread_spawn_channel, discord.TextChannel):
            return

        # Attempt to create the thread
        try:
            thread_channel = await thread_spawn_channel.create_thread(
                name=f"Custom Game for {answer.text}",
                type=discord.ChannelType.private_thread,
                reason=Canned.POLL_THREAD_CREATION_THRESHOLD_REACHED,
            )
        except discord.Forbidden:
            return

        # Set thread created flag in db entry
        await self.bot.db.add_poll_threads_entry(
            payload.answer_id, payload.message_id, thread_channel.id
        )

        # Create list of all members that need to be added. Includes:
        #   - Poll respondents
        #   - Bot administrators
        members_to_add = [
            member
            async for member in answer.voters()
            if isinstance(member, discord.Member)
        ]
        admin_ids = await self.bot.db.get_admin_entry(
            thread_channel.guild.id, owner_id=thread_channel.guild.owner_id
        )
        for _id in admin_ids:
            member = thread_channel.guild.get_member(_id)
            if member is None or member in members_to_add:
                continue
            members_to_add.append(member)

        # Try to add all voters into the private thread
        for member in members_to_add:
            try:
                await thread_channel.add_user(member)
            except discord.Forbidden:
                pass

    async def _handle_raw_poll_vote_remove(
        self, payload: discord.RawPollVoteActionEvent
    ) -> None:
        # Only handle events dispatched from within a guild
        if payload.guild_id is None:
            return

        # Check if a thread exists for the given answer
        thread_channel_id = await self.bot.db.get_poll_threads_channel_id(
            payload.answer_id, payload.message_id
        )
        if thread_channel_id is None:
            return

        # Get the thread channel
        thread_channel = self.bot.get_channel(thread_channel_id)
        if not isinstance(thread_channel, discord.Thread):
            return

        # Get member associated with this event
        member = thread_channel.guild.get_member(payload.user_id)
        if member is None:
            return

        # Do not the member from the thread if they are a designated bot
        # administrator or the guild owner
        if await admin_check(self.bot, member):
            return

        # Try to remove the member from the thread
        try:
            await thread_channel.remove_user(member)
        except discord.Forbidden:
            pass

    @app_commands.command(
        name="poll",
        description="Create a persistent availability poll for the current week in the current text channel",
    )
    async def _poll_command(self, interaction: discord.Interaction):
        # Typehint asserts
        assert isinstance(interaction.user, discord.Member)
        assert isinstance(interaction.channel, discord.TextChannel)
        assert interaction.guild
        assert self.bot.user

        # Check for admin perms
        is_admin = await admin_check(self.bot, interaction.user)
        if not is_admin:
            return await interaction.response.send_message(
                Canned.NO_ADMIN_PERM, **ephemeral()
            )

        # Get bot member for the guild
        bot_member = interaction.guild.get_member(self.bot.user.id)
        if bot_member is None:
            return await interaction.response.send_message(
                Canned.POLL_CMD_BOT_MEMBER_NONE, **ephemeral()
            )

        # Get create poll permission for the current channel
        if not interaction.channel.permissions_for(bot_member).send_polls:
            return await interaction.response.send_message(
                Canned.POLL_CMD_POLL_PERM, **ephemeral()
            )

        # Send configure poll modal
        poll_modal = PollModal(bot=self.bot)
        await interaction.response.send_modal(poll_modal)

        # Wait for interaction to finish
        await poll_modal.wait()
        if not poll_modal.is_valid:
            return

        # Get selected thread spawn channel ID
        thread_spawn_channel_id = poll_modal.thread_spawn_channel_select.id

        # Get list of days for the current week
        day = datetime.fromtimestamp(datetime.now().timestamp(), tz=UTC)
        base_day = day - timedelta(days=day.weekday())
        days = [
            f"{day_str} - {(base_day + timedelta(days=day_index)).strftime(r'%m/%d')}"
            for (day_index, day_str) in enumerate(calendar.day_name)
        ]

        # Create poll
        availability_poll = discord.Poll(
            question="LIST YOUR AVAILABILITY THIS WEEK",
            duration=timedelta(days=7),
            multiple=True,
        )

        # Add all selectable options
        for option in days:
            availability_poll.add_answer(text=option)

        # Send the poll
        message = await interaction.channel.send(poll=availability_poll)

        # Typehint assert
        assert availability_poll.expires_at

        # Add poll entry to db
        await self.bot.db.add_poll_entry(
            message.id,
            interaction.channel.id,
            int(availability_poll.expires_at.timestamp()),
            thread_spawn_channel_id,
        )


async def setup(bot: Bot) -> None:
    await bot.add_cog(PollCog(bot))
