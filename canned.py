__all__ = ("Canned",)


from enum import StrEnum


class Canned(StrEnum):
    """Canned responses. Avoid unnecessary duplication."""

    # Creating temporary voice channel modal (ui/modal/create_vc.py)
    CREATE_VC_MODAL_ERR_GEN = (
        "An error occurred while configuring a temporary voice channel"
    )
    CREATE_VC_MODAL_ERR_BOT = "Cannot select a bot user as a stack member"
    CREATE_VC_MODAL_ERR_CATEGORY = (
        "The selected category must already contain at least one voice channel"
    )

    # VCCog (cogs/vc_cog.py)
    DEFAULT_CATEGORY_NAME = "5s"
    CREATE_CATEGORY_REASON = "Automatically created by 5s bot"
    COMMAND_CREATE_CATEGORY_REASON = (
        "Automatically created by 5s bot after execution of the /create command"
    )
    AUTODELETE_VOICE_CHANNEL_REASON = (
        "Automatically deleted by 5s bot after last member disconnected"
    )
