"""Folders, each inside another or at the top."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass

from docspace.errors import NotFound
from docspace.ids import new_id
from docspace.storage.database import Database, marks


@dataclass(frozen=True, slots=True)
class Folder:
    id: str
    parent_id: str | None
    owner_id: str
    name: str


def _folder(row: sqlite3.Row) -> Folder:
    return Folder(row["id"], row["parent_id"], row["owner_id"], row["name"])


class FolderStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add(self, name: str, owner_id: str, parent_id: str | None, now: int) -> Folder:
        folder = Folder(new_id(), parent_id, owner_id, name)
        self._db.run(
            "INSERT INTO folders (id, parent_id, owner_id, name, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            folder.id,
            folder.parent_id,
            folder.owner_id,
            folder.name,
            now,
        )
        return folder

    def get(self, folder_id: str) -> Folder:
        found = self.many([folder_id])
        if folder_id not in found:
            raise NotFound("no such folder")
        return found[folder_id]

    def many(self, folder_ids: Iterable[str]) -> dict[str, Folder]:
        """The folders that exist among these ids."""
        wanted = list(set(folder_ids))
        rows = self._db.all(f"SELECT * FROM folders WHERE id IN ({marks(wanted)})", *wanted)
        return {row["id"]: _folder(row) for row in rows}

    def owned_by(self, user_id: str) -> frozenset[str]:
        rows = self._db.all("SELECT id FROM folders WHERE owner_id = ?", user_id)
        return frozenset(row["id"] for row in rows)

    def children(self, folder_id: str) -> list[Folder]:
        rows = self._db.all(
            "SELECT * FROM folders WHERE parent_id = ? ORDER BY name, id", folder_id
        )
        return [_folder(row) for row in rows]

    def top_of(self, user_id: str) -> list[Folder]:
        """The person's own folders that are not inside another one."""
        rows = self._db.all(
            "SELECT * FROM folders WHERE owner_id = ? AND parent_id IS NULL ORDER BY name, id",
            user_id,
        )
        return [_folder(row) for row in rows]

    def rename(self, folder_id: str, name: str) -> None:
        self._db.run("UPDATE folders SET name = ? WHERE id = ?", name, folder_id)

    def is_empty(self, folder_id: str) -> bool:
        row = self._db.one(
            "SELECT EXISTS (SELECT 1 FROM folders WHERE parent_id = ?) "
            "OR EXISTS (SELECT 1 FROM documents WHERE folder_id = ?) AS used",
            folder_id,
            folder_id,
        )
        return row is None or not row["used"]
