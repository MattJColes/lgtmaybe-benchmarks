"""Folders and documents shared with people and groups."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from enum import StrEnum

from docspace.access.changes import AccessChanges
from docspace.access.groups import GroupStore
from docspace.access.roles import Role
from docspace.storage.database import Database, marks


class HolderKind(StrEnum):
    USER = "user"
    GROUP = "group"


@dataclass(frozen=True, slots=True)
class Grant:
    item_id: str
    holder_id: str
    kind: HolderKind
    role: Role


class GrantStore:
    """Roles given on an item. Item ids are unique across folders and documents."""

    def __init__(self, db: Database, groups: GroupStore, changes: AccessChanges) -> None:
        self._db = db
        self._groups = groups
        self._changes = changes

    def give(self, grant: Grant) -> None:
        """Share an item, replacing the role the holder already had on it."""
        self._db.run(
            "INSERT INTO grants (item_id, holder_id, kind, role) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (item_id, holder_id) DO UPDATE SET role = excluded.role",
            grant.item_id,
            grant.holder_id,
            grant.kind,
            grant.role,
        )
        self._changes.announce(grant.holder_id)

    def revoke(self, item_id: str, holder_id: str) -> bool:
        """Stop sharing an item with a holder; False if it was not shared with them."""
        grant = next((g for g in self.on_item(item_id) if g.holder_id == holder_id), None)
        if grant is None:
            return False
        self._db.run("DELETE FROM grants WHERE item_id = ? AND holder_id = ?", item_id, holder_id)
        self._changes.announce(grant.holder_id)
        return True

    def people(self, grant: Grant) -> list[str]:
        """Everyone a grant reaches today."""
        if grant.kind is HolderKind.GROUP:
            return self._groups.members(grant.holder_id)
        return [grant.holder_id]

    def on_item(self, item_id: str) -> list[Grant]:
        rows = self._db.all(
            "SELECT * FROM grants WHERE item_id = ? ORDER BY kind, holder_id", item_id
        )
        return [
            Grant(item_id, row["holder_id"], HolderKind(row["kind"]), Role(row["role"]))
            for row in rows
        ]

    def best(self, holders: Collection[str], item_ids: Collection[str]) -> Role | None:
        """The highest role any of the holders has on any of the items."""
        row = self._db.one(
            f"SELECT MAX(role) AS role FROM grants WHERE holder_id IN ({marks(holders)}) "
            f"AND item_id IN ({marks(item_ids)})",
            *holders,
            *item_ids,
        )
        return None if row is None or row["role"] is None else Role(row["role"])

    def held_by(self, holders: Collection[str]) -> frozenset[str]:
        """Every item shared with any of the holders."""
        rows = self._db.all(
            f"SELECT DISTINCT item_id FROM grants WHERE holder_id IN ({marks(holders)})", *holders
        )
        return frozenset(row["item_id"] for row in rows)

    def clear_item(self, item_id: str) -> None:
        """Forget who an item was shared with, as part of deleting it."""
        self._db.run("DELETE FROM grants WHERE item_id = ?", item_id)
