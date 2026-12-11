from __future__ import annotations

import traceback
from typing import TYPE_CHECKING

import discord

from canned import Canned
from exc import CategoryChannelSelectException, ModalBotUserException

if TYPE_CHECKING:
    from bot import Bot

__all__ = ("CreateVCModal",)


class CreateVCModal(discord.ui.Modal):
    def __init__(self, *, bot: Bot, interacting_member: discord.Member) -> None:
        super().__init__(title="Create Stack Voice Channel")
        self.bot = bot
        self.interacting_user = interacting_member

        # Validity flag
        self.is_valid: bool = False

        # Component typehints
        self.__channel_name: discord.ui.Label
        self.__game_name: discord.ui.Label
        self.__stack_members: discord.ui.Label
        self.__attached_category_channel: discord.ui.Label

        # Actually create/add components to the modal
        self.init_components()

    @property
    def channel_name(self) -> str:
        # Ensure access only after modal has been successfully submitted
        if not self.is_valid:
            raise ValueError

        # Typehint assert
        assert isinstance(self.__channel_name.component, discord.ui.TextInput)

        return self.__channel_name.component.value

    @property
    def game_name(self) -> str | None:
        # Ensure access only after modal has been successfully submitted
        if not self.is_valid:
            raise ValueError

        # Typehint assert
        assert isinstance(self.__game_name.component, discord.ui.TextInput)

        return self.__game_name.component.value

    @property
    def stack_members(self) -> list[discord.Member]:
        # Ensure access only after modal has been successfully submitted
        if not self.is_valid:
            raise ValueError

        # Typehint assert
        assert isinstance(self.__stack_members.component, discord.ui.UserSelect)

        # Insert interacting user in stack members, if not already selected
        members = self.__stack_members.component.values
        if not self.interacting_user in members:
            members.append(self.interacting_user)

        return [member for member in members if isinstance(member, discord.Member)]

    @property
    def attached_category_channel(self) -> discord.CategoryChannel:
        # Ensure access only after modal has been successfully submitted
        if not self.is_valid:
            raise ValueError

        # Typehint assert
        assert isinstance(
            self.__attached_category_channel.component, discord.ui.ChannelSelect
        )
        assert isinstance(
            self.__attached_category_channel.component.values[0],
            discord.app_commands.AppCommandChannel,
        )

        # Resolve channel and ensure it is a discord.CategoryChannel
        channel = self.__attached_category_channel.component.values[0].resolve()
        assert isinstance(channel, discord.CategoryChannel)

        return channel

    def init_components(self) -> None:
        # Channel name
        self.__channel_name = discord.ui.Label(
            text="Stack Name",
            description="What is the name of your stack?",
            component=discord.ui.TextInput(
                style=discord.TextStyle.short,
                placeholder="Enter stack name here",
                min_length=1,
                max_length=40,
            ),
        )

        # Game name
        self.__game_name = discord.ui.Label(
            text="Game Name",
            description="What game will your stack be playing in this voice channel?",
            component=discord.ui.TextInput(
                style=discord.TextStyle.short,
                placeholder="Enter game name here (optional)",
                max_length=40,
                required=False,
            ),
        )

        # Stack members
        self.__stack_members = discord.ui.Label(
            text="Stack Members",
            description="Select at least one member. Only these people will be able to speak. You are already included.",
            component=discord.ui.UserSelect(
                min_values=1,
                max_values=25,
                default_values=[self.interacting_user],
                required=True,
            ),
        )

        # Attached voice channel
        self.__attached_category_channel = discord.ui.Label(
            text="Channel Placement",
            description="Under what category should this channel be placed in on the channel list?",
            component=discord.ui.ChannelSelect(
                channel_types=[discord.ChannelType.category],
                placeholder="Select a channel",
                min_values=1,
                max_values=1,
                required=True,
            ),
        )

        # Add all items to the modal
        for item in [
            self.__channel_name,
            self.__game_name,
            self.__stack_members,
            self.__attached_category_channel,
        ]:
            self.add_item(item)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        # Immediately defer interaction response
        await interaction.response.defer()

        # Typechecks
        assert isinstance(self.__channel_name.component, discord.ui.TextInput)
        assert isinstance(self.__game_name.component, discord.ui.TextInput)
        assert isinstance(self.__stack_members.component, discord.ui.UserSelect)
        assert isinstance(
            self.__attached_category_channel.component, discord.ui.ChannelSelect
        )
        assert interaction.guild

        # Ensure no bots are selected
        members = self.__stack_members.component.values
        for member in members:
            if member.bot:
                raise ModalBotUserException

        # Insert yourself into stack members list if not already in it
        if not self.interacting_user in members:
            members.append(self.interacting_user)

        # Assert typehint for channel type
        category_channel = self.__attached_category_channel.component.values[0]
        assert isinstance(category_channel, discord.CategoryChannel)

        # Ensure selected category channel is one of the following
        #   - The only selectable option
        #   - Already has voice channels under it
        # This check is to prevent annoying users creating the temporary
        # voice channel under resource/info categories that are not
        # intended for this purpose
        if not (
            len(interaction.guild.categories) == 1
            or len(category_channel.voice_channels) > 0
        ):
            raise CategoryChannelSelectException

        # Set is_valid flag to true and stop listening
        self.is_valid = True

        # Stop listening
        self.stop()

    async def on_error(
        self, interaction: discord.Interaction, error: Exception
    ) -> None:
        # Log error
        self.bot.logger.error(
            f"An exception occurred when creating temporary voice channel: {error}"
        )
        traceback.print_exception(type(error), error, error.__traceback__)

        # Get appropriate error message to send to the user
        msg = Canned.CREATE_VC_MODAL_ERR_GEN
        if isinstance(error, CategoryChannelSelectException):
            msg = Canned.CREATE_VC_MODAL_ERR_CATEGORY
        elif isinstance(error, ModalBotUserException):
            msg = Canned.CREATE_VC_MODAL_ERR_BOT

        # Send error message to user
        await interaction.followup.send(msg, ephemeral=True)

        # Stop listening
        self.stop()
