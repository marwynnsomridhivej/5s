from pathlib import Path

import aiosqlite
import discord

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
            # Temporary voice channels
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

            # Per guild bot administrators
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS
                admins(
                    guild_id INTEGER PRIMARY KEY,
                    user_ids TEXT NOT NULL
                );
                """
            )

            # Poll message IDs
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS
                polls(
                    message_id INTEGER PRIMARY KEY,
                    channel_id INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    thread_spawn_channel_id INTEGER NOT NULL
                );
                """
            )

            # Poll thread IDs
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS
                poll_threads(
                    answer_id INTEGER NOT NULL,
                    poll_message_id INTEGER NOT NULL,
                    thread_channel_id INTEGER NOT NULL,
                    PRIMARY KEY (answer_id, poll_message_id)
                );
                """
            )

            # Commit changes
            await db.commit()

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

    async def get_all_voice_channel_entries(
        self,
    ) -> list[tuple[int, list[int], int, int]]:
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

    async def set_admin_entry(
        self, guild_id: int, admin_ids: list[discord.Member]
    ) -> None:
        # Stringify list of users
        str_user_ids = ",".join([str(member.id) for member in admin_ids])

        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO admins (guild_id, user_ids)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET
                    user_ids = excluded.user_ids;
                """,
                (
                    guild_id,
                    str_user_ids,
                ),
            )
            await db.commit()

    async def get_admin_entry(
        self, guild_id: int, owner_id: int | None = None
    ) -> list[int]:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                "SELECT user_ids FROM admins WHERE guild_id = ?;", (guild_id,)
            )
            res = await cursor.fetchone()

        # Craft user_ids list
        user_ids = []
        if res is not None:
            # Typehint assert
            str_user_ids = res[0]
            assert isinstance(str_user_ids, str)

            user_ids = [int(user_id) for user_id in str_user_ids.split(",")]

        if owner_id and not owner_id in user_ids:
            user_ids.append(owner_id)

        return user_ids

    async def add_poll_entry(
        self,
        message_id: int,
        channel_id: int,
        expires_at: int,
        thread_spawn_channel_id: int,
    ) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO polls (message_id, channel_id, expires_at, thread_spawn_channel_id)
                VALUES (?, ?, ?, ?);
                """,
                (
                    message_id,
                    channel_id,
                    expires_at,
                    thread_spawn_channel_id,
                ),
            )
            await db.commit()

    async def get_poll_entry(self, message_id: int) -> tuple[int, int, int] | None:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                """
                SELECT message_id, expires_at, thread_spawn_channel_id FROM polls
                WHERE message_id = ?;
                """,
                (message_id,),
            )
            row = await cursor.fetchone()

        # There is a chance the row finds nothing
        return (row[0], row[1], row[2]) if row else None

    async def get_all_poll_entries(self) -> list[tuple[int, int, int, int]]:
        async with aiosqlite.connect(self.path) as db:
            rows = await db.execute_fetchall("SELECT * FROM polls")

        # Build entries list
        entries = []
        for message_id, channel_id, expires_at, thread_spawn_channel_id in rows:
            # Typehint asserts
            assert isinstance(message_id, int)
            assert isinstance(channel_id, int)
            assert isinstance(expires_at, int)
            assert isinstance(thread_spawn_channel_id, int)

            entries.append(
                (message_id, channel_id, expires_at, thread_spawn_channel_id)
            )
        return entries

    async def remove_poll_entry(self, message_id: int) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM polls WHERE message_id = ?;", (message_id,))
            await db.commit()

    async def add_poll_threads_entry(
        self, answer_id: int, poll_message_id: int, thread_channel_id: int
    ) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO poll_threads(answer_id, poll_message_id, thread_channel_id)
                VALUES (?, ?, ?);
                """,
                (
                    answer_id,
                    poll_message_id,
                    thread_channel_id,
                ),
            )
            await db.commit()

    async def get_poll_threads_channel_id(
        self, answer_id: int, message_id: int
    ) -> int | None:
        async with aiosqlite.connect(self.path) as db:
            cursor = await db.execute(
                """
                SELECT thread_channel_id FROM poll_threads
                WHERE answer_id = ? AND poll_message_id = ?;
                """,
                (
                    answer_id,
                    message_id,
                ),
            )
            row = await cursor.fetchone()

        return row[0] if row else None

    async def get_all_poll_threads_entries(self) -> list[tuple[int, int, int]]:
        async with aiosqlite.connect(self.path) as db:
            rows = await db.execute_fetchall("SELECT * FROM poll_threads")

        # Build entries list
        entries = []
        for answer_id, poll_message_id, thread_channel_id in rows:
            # Typehint asserts
            assert isinstance(answer_id, int)
            assert isinstance(poll_message_id, int)
            assert isinstance(thread_channel_id, int)

            entries.append((answer_id, poll_message_id, thread_channel_id))
        return entries

    async def remove_poll_threads_entry(self, message_id: int) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "DELETE FROM poll_threads WHERE poll_message_id = ?;", (message_id,)
            )
            await db.commit()
