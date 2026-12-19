"""The people in the workspace."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from docspace.errors import NotFound
from docspace.ids import new_id
from docspace.storage.database import Database, marks


@dataclass(frozen=True, slots=True)
class User:
    id: str
    name: str
    email: str
    admin: bool


class UserStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add(self, name: str, email: str, *, admin: bool = False) -> User:
        user = User(new_id(), name, email, admin)
        self._db.run(
            "INSERT INTO users (id, name, email, admin) VALUES (?, ?, ?, ?)",
            user.id,
            user.name,
            user.email,
            user.admin,
        )
        return user

    def get(self, user_id: str) -> User:
        found = self.many([user_id])
        if user_id not in found:
            raise NotFound("no such user")
        return found[user_id]

    def many(self, user_ids: Iterable[str]) -> dict[str, User]:
        """The users that exist among these ids."""
        wanted = list(set(user_ids))
        rows = self._db.all(
            f"SELECT id, name, email, admin FROM users WHERE id IN ({marks(wanted)})", *wanted
        )
        return {
            row["id"]: User(row["id"], row["name"], row["email"], bool(row["admin"]))
            for row in rows
        }
