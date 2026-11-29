import json
import os


class Config:
    __slots__ = (
        "__prefix",
        "__token",
        "cogs",
        "log_dir",
        "owner_ids",
        "test_guild_id",
    )

    def __init__(self) -> None:
        with open("./config.json", "r") as file:
            data = json.loads(file.read())

        self.__prefix: str = data["prefix"]
        self.__token: str = data["token"]
        self.log_dir: str = data["log_dir"]
        self.owner_ids: set[int] = set(data["owner_ids"])
        self.test_guild_id: int = data["test_guild_id"]

        # Dynamically find cogs based on filename criteria
        self.cogs = [
            f"cogs.{_dir[:-3]}"
            for _dir in os.listdir("./cogs")
            if _dir.endswith("_cog.py")
        ]

        # Create log dir if not already created
        if not os.path.exists(self.log_dir):
            os.mkdir(self.log_dir)

    @property
    def prefix(self) -> str:
        return self.__prefix

    @property
    def token(self) -> str:
        return self.__token
