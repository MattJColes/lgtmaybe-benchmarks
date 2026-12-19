"""Documents shared with people."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.access.roles import Role
from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Grant:
    item_id: str
    user_id: str
    role: Role


class GrantStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    def give(self, grant: Grant) -> None:
        """Share an item, replacing the role the person already had on it."""
        self._db.run(
            "INSERT INTO grants (item_id, user_id, role) VALUES (?, ?, ?) "
            "ON CONFLICT (item_id, user_id) DO UPDATE SET role = excluded.role",
            grant.item_id,
            grant.user_id,
            grant.role,
        )

    def revoke(self, item_id: str, user_id: str) -> bool:
        removed = self._db.run(
            "DELETE FROM grants WHERE item_id = ? AND user_id = ?", item_id, user_id
        )
        return removed > 0

    def on_item(self, item_id: str) -> list[Grant]:
        rows = self._db.all("SELECT user_id, role FROM grants WHERE item_id = ?", item_id)
        return [Grant(item_id, row["user_id"], Role(row["role"])) for row in rows]

    def role(self, user_id: str, item_id: str) -> Role | None:
        row = self._db.one(
            "SELECT role FROM grants WHERE item_id = ? AND user_id = ?", item_id, user_id
        )
        return None if row is None else Role(row["role"])

    def clear_item(self, item_id: str) -> None:
        self._db.run("DELETE FROM grants WHERE item_id = ?", item_id)
