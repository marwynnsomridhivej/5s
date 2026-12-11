from datetime import datetime

import discord

__all__ = ("set_admin_embed",)


def set_admin_embed(
    *,
    admin_members: list[discord.Member],
    timestamp: datetime,
    avatar_url: str,
) -> discord.Embed:
    return (
        discord.Embed(
            title="Bot Administrators Updated",
            description="The designated bot administrators in this server were "
            + "successfully updated.",
            color=discord.Color.blurple(),
            timestamp=timestamp,
        )
        .set_thumbnail(url=avatar_url)
        .add_field(
            name="Designated Bot Administrators",
            value=" ".join([member.mention for member in admin_members]),
        )
    )
