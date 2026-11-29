from pathlib import Path

import aiosqlite

__all__ = ("DatabaseManager",)


class DatabaseManager:
    __slots__ = ("path",)

    def __init__(self) -> None:
        self.path = Path("./5s.db")

    async def intialise_db(self) -> None:
        # Create empty 5s.db file if it does not already exist
        if not self.path.exists():
            self.path.touch()

        # Create tables
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS
                channels(
                    channel_id INTEGER PRIMARY KEY,
                    stack_ids TEXT NOT NULL,
                    text_channel_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL
                );
                """
            )

    async def add_voice_channel_entry(
        self,
        channel_id: int,
        stack_ids: list[int],
        text_channel_id: int,
        message_id: int,
    ) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT INTO channels (channel_id, stack_ids, text_channel_id, message_id) VALUES (?, ?, ?, ?);",
                (
                    channel_id,
                    ",".join([str(_id) for _id in stack_ids]),
                    text_channel_id,
                    message_id,
                ),
            )
            await db.commit()

    async def remove_voice_channel_entry(self, channel_id: int) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "DELETE FROM channels WHERE channel_id = ?;",
                (channel_id,),
            )
            await db.commit()

    async def get_all_entries(self) -> list[tuple[int, list[int], int, int]]:
        async with aiosqlite.connect(self.path) as db:
            rows = await db.execute_fetchall("SELECT * FROM channels;")

        # Build entries list
        entries = []
        for channel_id, stack_ids, text_channel_id, message_id in rows:
            # Typehint asserts
            assert isinstance(channel_id, int)
            assert isinstance(stack_ids, str)
            assert isinstance(text_channel_id, int)
            assert isinstance(message_id, int)

            entries.append(
                (
                    channel_id,
                    [int(_id) for _id in stack_ids.split(",")],
                    text_channel_id,
                    message_id,
                )
            )

        return entries
