__all__ = (
    "BotException",
    "CategoryChannelSelectException",
    "ModalBotUserException",
    "PrivateThreadPermissionException",
)


class BotException(Exception):
    pass


class ModalBotUserException(BotException):
    pass


class CategoryChannelSelectException(BotException):
    pass


class PrivateThreadPermissionException(BotException):
    pass
