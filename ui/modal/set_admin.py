from __future__ import annotations

import traceback
from typing import TYPE_CHECKING

import discord

from canned import Canned
from exc import ModalBotUserException

if TYPE_CHECKING:
    from bot import Bot

__all__ = ("SetAdminModal",)


class SetAdminModal(discord.ui.Modal):
    def __init__(
        self,
        *,
        bot: Bot,
        guild_owner: discord.Member,
        previous_admin_members: list[discord.Member],
    ) -> None:
        super().__init__(title="Configure Bot Administrators")
        self.bot = bot
        self.guild_owner = guild_owner
        self.previous_admin_members = previous_admin_members

        # Validity flag
        self.is_valid: bool = False

        # Component typehints
        self.__admin_members: discord.ui.Label

        # Actually create/add components to the modal
        self.init_components()

    @property
    def admin_members(self) -> list[discord.Member]:
        # Ensure access only after modal has been successfully submitted
        if not self.is_valid:
            raise ValueError

        # Typehint assert
        assert isinstance(self.__admin_members.component, discord.ui.UserSelect)

        # Insert interacting user in stack members, if not already selected
        members = self.__admin_members.component.values
        if not self.guild_owner in members:
            members.append(self.guild_owner)

        return [member for member in members if isinstance(member, discord.Member)]

    def init_components(self) -> None:
        # Bot administrators
        self.__admin_members = discord.ui.Label(
            text="Designate Users",
            description="Select up to 25 users to designate as bot administrator for this server. You are already included.",
            component=discord.ui.UserSelect(
                min_values=0,
                max_values=25,
                default_values=self.previous_admin_members or [self.guild_owner],
                required=False,
            ),
        )

        # Add all items to the modal
        self.add_item(self.__admin_members)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        # Immediately defer interaction response
        await interaction.response.defer()

        # Typechecks
        assert isinstance(self.__admin_members.component, discord.ui.UserSelect)
        assert interaction.guild

        # Ensure no bots are selected
        members = self.__admin_members.component.values
        for member in members:
            if member.bot:
                raise ModalBotUserException

        # Insert yourself into stack members list if not already in it
        if not self.guild_owner in members:
            members.append(self.guild_owner)

        # Length check to ensure valid number of preselected options
        if len(members) > 25:
            raise ValueError("Too many users selected")

        # Set is_valid flag to true and stop listening
        self.is_valid = True

        # Stop listening
        self.stop()

    async def on_error(
        self, interaction: discord.Interaction, error: Exception
    ) -> None:
        # Log error
        self.bot.logger.error(
            f"An exception occurred when configuring bot administrators: {error}"
        )
        traceback.print_exception(type(error), error, error.__traceback__)

        # Get appropriate error message to send to the user
        msg = Canned.SET_ADMIN_MODAL_ERR_GEN
        if isinstance(error, ModalBotUserException):
            msg = Canned.SET_ADMIN_MODAL_ERR_BOT
        elif isinstance(error, ValueError):
            msg = Canned.SET_ADMIN_MODAL_ERR_BOUNDS

        # Send error message to user
        await interaction.followup.send(msg, ephemeral=True)

        # Stop listening
        self.stop()
