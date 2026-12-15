"""Folders, each inside another or at the top."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from docspace.errors import NotFound
from docspace.ids import new_id
from docspace.storage.database import Database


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
        row = self._db.one("SELECT * FROM folders WHERE id = ?", folder_id)
        if row is None:
            raise NotFound("no such folder")
        return _folder(row)

    def children(self, folder_id: str) -> list[Folder]:
        rows = self._db.all(
            "SELECT * FROM folders WHERE parent_id = ? ORDER BY name, id", folder_id
        )
        return [_folder(row) for row in rows]
