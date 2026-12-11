from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

from canned import Canned
from ui.embed import set_admin_embed
from ui.modal import SetAdminModal
from util import admin_check, ephemeral

if TYPE_CHECKING:
    from bot import Bot


class AdminCog(commands.Cog):
    def __init__(self, bot: Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.logger.info("[AdminCog] Successfully loaded")

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return isinstance(interaction.channel, discord.TextChannel)

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(
                Canned.APP_COMMAND_CHANNEL_TYPE_ERR, **ephemeral()
            )

    @app_commands.command(name="admin", description="Designate bot administrators")
    async def _admin_command(self, interaction: discord.Interaction):
        # Typehint asserts
        assert isinstance(interaction.user, discord.Member)
        assert self.bot.user
        assert interaction.guild

        # Check for owner perms
        is_owner = await admin_check(self.bot, interaction.user, owner_only=True)
        if not is_owner:
            return await interaction.response.send_message(
                Canned.NO_OWNER_PERM, **ephemeral()
            )

        # Get current bot admins list
        current_admin_members = []
        current_admin_ids = await self.bot.db.get_admin_entry(
            interaction.guild.id, interaction.guild.owner_id
        )
        for _id in current_admin_ids:
            member = interaction.guild.get_member(_id)
            if not member:
                continue
            current_admin_members.append(member)

        # Create and send modal to user
        set_admin_modal = SetAdminModal(
            bot=self.bot,
            guild_owner=interaction.user,
            previous_admin_members=current_admin_members,
        )
        await interaction.response.send_modal(set_admin_modal)

        # Wait for interaction to finish
        await set_admin_modal.wait()
        if not set_admin_modal.is_valid:
            return

        # Update admins list
        await self.bot.db.set_admin_entry(
            interaction.guild.id,
            set_admin_modal.admin_members,
        )

        # Confirm that changes have been made to the user
        await interaction.followup.send(
            embed=set_admin_embed(
                admin_members=set_admin_modal.admin_members,
                timestamp=datetime.now(),
                avatar_url=self.bot.user.display_avatar.url,
            ),
            ephemeral=True,
        )


async def setup(bot: Bot) -> None:
    await bot.add_cog(AdminCog(bot))
