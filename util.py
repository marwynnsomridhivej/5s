from collections.abc import Callable, Coroutine
from typing import Any

import discord

__all__ = (
    # Typehints
    "EventHandlerType",
    "OverwriteType",
    # Functions
    "ephemeral",
)


# Util functions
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
)
