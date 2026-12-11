from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import TYPE_CHECKING, Any

import discord

if TYPE_CHECKING:
    from bot import Bot

__all__ = (
    # Typehints
    "EventHandlerType",
    "OverwriteType",
    # Functions
    "admin_check",
    "ephemeral",
)


# Util functions
async def admin_check(
    bot: Bot, member: discord.Member, owner_only: bool = False
) -> bool:
    # For some reason, could be None
    guild_owner_id = member.guild.owner_id

    # If owner_only, quick check and return
    if owner_only and guild_owner_id == member.id:
        return True

    # Retrieve stored list of admin user IDs
    admin_ids = await bot.db.get_admin_entry(member.guild.id)

    # If guild_owner_id exists but is not in the admin_ids list, add it
    if guild_owner_id is not None and guild_owner_id not in admin_ids:
        admin_ids.append(guild_owner_id)

    # Check if the member's ID is in the admin_ids list
    return member.id in admin_ids


def ephemeral(*, seconds: int | None = 5) -> dict:
    return {
        "ephemeral": True,
        "delete_after": seconds,
    }


# Typehints
type OverwriteType = dict[
    discord.Role | discord.Member | discord.Object, discord.PermissionOverwrite
]
type CoroType = Coroutine[Any, Any, None]
type EventHandlerType = (
    Callable[[discord.Member, discord.VoiceState, discord.VoiceState], CoroType]
    | Callable[[discord.abc.GuildChannel], CoroType]
    | Callable[[discord.RawPollVoteActionEvent], CoroType]
    | Callable[[discord.RawMessageDeleteEvent], CoroType]
)
