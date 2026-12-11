from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from canned import Canned
from monitor import MonitorEntry
from ui.embed import create_vc_embed
from ui.modal import CreateVCModal
from util import EventHandlerType, OverwriteType, ephemeral

if TYPE_CHECKING:
    from bot import Bot


class VCCog(commands.Cog):
    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.channel_monitor: dict[int, MonitorEntry] = {}

    async def cog_load(self) -> None:
        # Load event handlers
        _handlers: dict[EventHandlerType, str] = {
            self._handle_voice_state_update: "voice_state_update",
            self._handle_channel_delete: "guild_channel_delete",
        }
        for coro, event in _handlers.items():
            self.bot.add_listener(coro, f"on_{event}")

        self.bot.logger.info("[VCCog] Successfully loaded")

        # Initialise channel monitor and check if channels exist
        self.bot.loop.create_task(self.init_channel_monitor())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return isinstance(interaction.channel, discord.TextChannel)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(
                Canned.APP_COMMAND_CHANNEL_TYPE_ERR, **ephemeral()
            )

    async def _delete_associated_message(self, text_channel_id, message_id) -> None:
        # Get text channel the voice channel creation message was sent in,
        # if it exists
        text_channel = self.bot.get_channel(text_channel_id)
        if not isinstance(text_channel, discord.TextChannel):
            return

        # Delete the actual message, if it exists
        message = text_channel.get_partial_message(message_id)
        if message is not None:
            try:
                await message.delete()
            except (discord.NotFound, discord.Forbidden):
                pass

    async def init_channel_monitor(self) -> None:
        # Wait until bot cache is built and ready
        await self.bot.wait_until_ready()

        # Get all entries
        entries = await self.bot.db.get_all_voice_channel_entries()

        # Check if channels still exist
        for channel_id, stack_ids, text_channel_id, message_id in entries:
            # Acquire voice channel, if it exists
            voice_channel = self.bot.get_channel(channel_id)

            # If the voice channel exists and at least one member of the stack
            # is connected, add channel_id to channel monitor and go next
            if isinstance(voice_channel, discord.VoiceChannel) and any(
                member.id in stack_ids for member in voice_channel.members
            ):
                self.channel_monitor[channel_id] = MonitorEntry(
                    stack_ids=stack_ids,
                    text_channel_id=text_channel_id,
                    message_id=message_id,
                )
                continue

            # Otherwise, delete entry associated with channel_id from database
            await self.bot.db.remove_voice_channel_entry(channel_id)

            # Try to delete the voice channel
            if isinstance(voice_channel, discord.VoiceChannel):
                try:
                    await voice_channel.delete(
                        reason=Canned.AUTODELETE_VOICE_CHANNEL_REASON
                    )
                except (discord.NotFound, discord.Forbidden):
                    pass

            # Try to delete the voice channel creation message
            await self._delete_associated_message(text_channel_id, message_id)

    async def _handle_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        # If not a connect or disconnect event, ignore
        if before.channel == after.channel:
            return

        # Check if event signifies an initial stack member join
        if after.channel is not None:
            # Check if the joined voice channel has an entry we are monitoring
            entry = self.channel_monitor.get(after.channel.id)

            # Mark autodelete eligible if someone from the stack joins
            if entry and member.id in entry.stack_ids and not entry.can_autodelete:
                entry.mark_autodelete_eligible()
                return

        # Check if event signifies voice disconnect
        if before.channel is None:
            return

        # Check if we have an entry associated with the before channel
        entry = self.channel_monitor.get(before.channel.id)
        if entry is None:
            return

        # If autodelete is not activated, ignore
        if not entry.can_autodelete:
            return

        # Delete the channel if no stack members are present
        if not any(
            connected_member.id in entry.stack_ids
            for connected_member in before.channel.members
        ):
            try:
                await before.channel.delete(
                    reason=Canned.AUTODELETE_VOICE_CHANNEL_REASON
                )
            except (discord.NotFound, discord.Forbidden):
                pass

    async def _handle_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        # Check if the channel has an ID of one in the channel monitor
        entry = self.channel_monitor.get(channel.id)
        if entry is None:
            return

        # Remove associated database entry
        await self.bot.db.remove_voice_channel_entry(channel.id)

        # Delete voice channel creation message, if it exists
        await self._delete_associated_message(entry.text_channel_id, entry.message_id)

        # Remove channel ID from channel monitor
        del self.channel_monitor[channel.id]

    @app_commands.command(name="create", description="Create a temporary voice channel")
    async def _create_command(self, interaction: discord.Interaction):
        # Typehint asserts
        assert self.bot.user
        assert interaction.guild
        assert isinstance(interaction.channel, discord.TextChannel)
        assert isinstance(interaction.user, discord.Member)

        # Get current timestamp on execution
        timestamp = datetime.now(tz=UTC)

        # Create a category if the guild does not already have one
        if not interaction.guild.categories:
            await interaction.guild.create_category(
                Canned.DEFAULT_CATEGORY_NAME, reason=Canned.CREATE_CATEGORY_REASON
            )

        # Create and send modal to user
        create_vc_modal = CreateVCModal(
            bot=self.bot, interacting_member=interaction.user
        )
        await interaction.response.send_modal(create_vc_modal)

        # Wait for interaction to finish
        await create_vc_modal.wait()
        if not create_vc_modal.is_valid:
            return

        # Create new voice channel name
        voice_channel_name = create_vc_modal.channel_name
        if create_vc_modal.game_name:
            voice_channel_name += f" - {create_vc_modal.game_name}"

        # Create overwrites mapping for new voice channel
        overwrites: OverwriteType = {
            interaction.guild.default_role: discord.PermissionOverwrite(
                speak=False,
                stream=False,
                use_soundboard=False,
                use_external_sounds=False,
            )
        }

        # Allow members of the stack to speak and stream
        for member in create_vc_modal.stack_members:
            overwrites[member] = discord.PermissionOverwrite(
                speak=True,
                stream=True,
            )

        # Create voice channel under the designated category
        voice_channel = (
            await create_vc_modal.attached_category_channel.create_voice_channel(
                voice_channel_name,
                reason=Canned.COMMAND_CREATE_CATEGORY_REASON,
                overwrites=overwrites,
            )
        )

        # Notify of successful channel creation
        message = await interaction.channel.send(
            content=voice_channel.jump_url,
            embed=create_vc_embed(
                stack_members=create_vc_modal.stack_members,
                originator=interaction.user,
                timestamp=timestamp,
                avatar_url=self.bot.user.display_avatar.url,
            ),
            allowed_mentions=discord.AllowedMentions.none(),
        )

        # Get the user IDs of stack members
        stack_ids = [member.id for member in create_vc_modal.stack_members]

        # Add created MonitorEntry to channel monitor
        self.channel_monitor[voice_channel.id] = MonitorEntry(
            stack_ids=stack_ids,
            text_channel_id=interaction.channel.id,
            message_id=message.id,
        )

        # Add created voice channel to database
        await self.bot.db.add_voice_channel_entry(
            voice_channel.id,
            stack_ids,
            interaction.channel.id,
            message.id,
        )


async def setup(bot: Bot) -> None:
    await bot.add_cog(VCCog(bot))
