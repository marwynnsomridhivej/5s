__all__ = ("Canned",)


from enum import StrEnum


class Canned(StrEnum):
    """Canned responses. Avoid unnecessary duplication."""

    # Global app command error messages
    APP_COMMAND_CHANNEL_TYPE_ERR = "This command must be executed in a text channel"

    # Creating temporary voice channel modal (ui/modal/create_vc.py)
    CREATE_VC_MODAL_ERR_GEN = (
        "An error occurred while configuring a temporary voice channel"
    )
    CREATE_VC_MODAL_ERR_BOT = "Cannot select a bot user as a stack member"
    CREATE_VC_MODAL_ERR_CATEGORY = (
        "The selected category must already contain at least one voice channel"
    )

    # Designating bot administrators per guild (ui/modal/set_admin.py)
    SET_ADMIN_MODAL_ERR_GEN = "An error occurred while configuring bot administrators"
    SET_ADMIN_MODAL_ERR_BOT = "Cannot select bot users as bot administrators"
    SET_ADMIN_MODAL_ERR_BOUNDS = "Please select up to 25 users, yourself included"

    # Configuring availability poll (ui/modal/poll.py)
    POLL_MODAL_ERR_GEN = "An error occurred while configuring availability poll"
    POLL_MODAL_ERR_PERMS = (
        "The bot does not have permission to create private threads in "
        + "the selected text channel"
    )

    # AdminCog (cogs/admin_cog.py)
    NO_OWNER_PERM = "You must be the server owner to execute this command"
    NO_ADMIN_PERM = (
        "You must be a designated bot administrator in this server "
        + "to execute this command"
    )

    # PollCog (cogs/poll_cog.py)
    POLL_THREAD_CREATION_THRESHOLD_REACHED = (
        "Enough players signified availability, thread created to facilitate "
        + "scheduling and organisation"
    )
    POLL_CMD_BOT_MEMBER_NONE = "Could not obtain bot member instance for the server"
    POLL_CMD_POLL_PERM = (
        "The bot does not have the required permission to create polls in this "
        + "channel/server. Enable the permission to use this command"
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
