__all__ = ("MonitorEntry",)


class MonitorEntry:
    __slots__ = (
        "__autodelete_eligible",
        "__message_id",
        "__stack_ids",
        "__text_channel_id",
    )

    def __init__(
        self,
        *,
        stack_ids: list[int],
        text_channel_id: int,
        message_id: int,
    ) -> None:
        self.__autodelete_eligible: bool = False
        self.__stack_ids = stack_ids
        self.__text_channel_id = text_channel_id
        self.__message_id = message_id

    @property
    def can_autodelete(self) -> bool:
        """Whether or not the voice channel is eligible for autodeletion upon
        all stack members leaving

        Returns:
            bool: Autodeletion eligibility
        """
        return self.__autodelete_eligible

    @property
    def stack_ids(self) -> list[int]:
        """The user IDs of designated stack members

        Returns:
            list[int]: A list of user IDs
        """
        return self.__stack_ids

    @property
    def text_channel_id(self) -> int:
        """The ID of the text channel the voice channel creation message was
        sent in

        Returns:
            int: The channel ID
        """
        return self.__text_channel_id

    @property
    def message_id(self) -> int:
        """The ID of the voice channel creation message

        Returns:
            int: The message ID
        """
        return self.__message_id

    def mark_autodelete_eligible(self) -> None:
        """Designate the voice channel is eligible for automatic deletion, since
        a stack member joined the voice channel
        """
        self.__autodelete_eligible = True
