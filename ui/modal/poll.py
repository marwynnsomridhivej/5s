from __future__ import annotations

import traceback
from typing import TYPE_CHECKING

import discord

from canned import Canned
from exc import PrivateThreadPermissionException

if TYPE_CHECKING:
    from bot import Bot

__all__ = ("PollModal",)


class PollModal(discord.ui.Modal):
    def __init__(self, *, bot: Bot) -> None:
        super().__init__(title="Configure Availability Poll")
        self.bot = bot

        # Validity flag
        self.is_valid: bool = False

        # Component typehints
        self.__thread_spawn_channel_select: discord.ui.Label

        # Actually create/add components to the modal
        self.init_components()

    @property
    def thread_spawn_channel_select(self) -> discord.TextChannel:
        # Ensure access only after modal has been successfully submitted
        if not self.is_valid:
            raise ValueError

        # Typehint assert
        assert isinstance(
            self.__thread_spawn_channel_select.component, discord.ui.ChannelSelect
        )

        # Get text channel
        text_channel = self.__thread_spawn_channel_select.component.values[0].resolve()
        assert isinstance(text_channel, discord.TextChannel)
        return text_channel

    def init_components(self) -> None:
        # Thread spawn channel select
        self.__thread_spawn_channel_select = discord.ui.Label(
            text="Select Parent Channel",
            description="Whenever a date reaches at least 10 players, a "
            + "thread will be spawned on this parent channel",
            component=discord.ui.ChannelSelect(
                channel_types=[discord.ChannelType.text],
                min_values=1,
                max_values=1,
                required=True,
            ),
        )

        for item in [self.__thread_spawn_channel_select]:
            self.add_item(item)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        # Immediately defer interaction response
        await interaction.response.defer()

        # Typehint asserts
        assert isinstance(
            self.__thread_spawn_channel_select.component, discord.ui.ChannelSelect
        )
        assert self.bot.user

        # Get channel and guild objects
        channel = self.__thread_spawn_channel_select.component.values[0].resolve()
        assert isinstance(channel, discord.TextChannel)
        assert channel.guild

        # Get bot member
        bot_member = channel.guild.get_member(self.bot.user.id)
        assert bot_member

        # Ensure bot can create private threads in the selected channel
        if not channel.permissions_for(bot_member).create_private_threads:
            raise PrivateThreadPermissionException

        # Set is_valid flag to true and stop listening
        self.is_valid = True

        # Stop listening
        self.stop()

    async def on_error(
        self, interaction: discord.Interaction, error: Exception
    ) -> None:
        # Log error
        self.bot.logger.error(
            f"An exception occurred when configuring availability poll: {error}"
        )
        traceback.print_exception(type(error), error, error.__traceback__)

        # Get appropriate error message to send to the user
        msg = Canned.POLL_MODAL_ERR_GEN
        if isinstance(error, PrivateThreadPermissionException):
            msg = Canned.POLL_MODAL_ERR_PERMS

        # Send error message to user
        await interaction.followup.send(msg, ephemeral=True)

        # Stop listening
        self.stop()
