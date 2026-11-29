from datetime import datetime

import discord

__all__ = ("create_vc_embed",)


def create_vc_embed(
    *,
    stack_members: list[discord.Member],
    originator: discord.Member,
    timestamp: datetime,
    avatar_url: str,
) -> discord.Embed:
    return (
        discord.Embed(
            title="Stack Voice Channel Created",
            description="This voice channel may be joined by everyone, but "
            + "only the designated stack members may speak and stream. When "
            + "all stack members have left this voice channel, it will be "
            + "automatically deleted.",
            color=discord.Color.blurple(),
            timestamp=timestamp,
        )
        .set_thumbnail(url=avatar_url)
        .add_field(
            name="Stack Members",
            value=" ".join([member.mention for member in stack_members]),
        )
        .set_footer(
            text=f"Command executed by {originator.display_name}",
            icon_url=originator.display_avatar.url,
        )
    )
