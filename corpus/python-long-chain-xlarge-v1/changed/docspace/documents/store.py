"""Documents, without their text."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass

from docspace.errors import EditConflict, NotFound
from docspace.ids import new_id
from docspace.storage.database import Database, marks


@dataclass(frozen=True, slots=True)
class Document:
    id: str
    folder_id: str
    owner_id: str
    title: str
    version: int
    updated_at: int
    restricted: bool = False


def _document(row: sqlite3.Row) -> Document:
    return Document(
        row["id"],
        row["folder_id"],
        row["owner_id"],
        row["title"],
        row["version"],
        row["updated_at"],
        bool(row["restricted"]),
    )


class DocumentStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    def add(self, folder_id: str, owner_id: str, title: str, now: int) -> Document:
        document = Document(new_id(), folder_id, owner_id, title, 1, now)
        self._db.run(
            "INSERT INTO documents "
            "(id, folder_id, owner_id, title, version, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 1, ?, ?)",
            document.id,
            folder_id,
            owner_id,
            title,
            now,
            now,
        )
        return document

    def get(self, document_id: str) -> Document:
        found = self.many([document_id])
        if not found:
            raise NotFound("no such document")
        return found[0]

    def many(self, document_ids: Iterable[str]) -> list[Document]:
        """The documents that exist among these ids, by title."""
        wanted = list(set(document_ids))
        rows = self._db.all(
            f"SELECT * FROM documents WHERE id IN ({marks(wanted)}) ORDER BY title, id", *wanted
        )
        return [_document(row) for row in rows]

    def in_folder(self, folder_id: str) -> list[Document]:
        rows = self._db.all(
            "SELECT * FROM documents WHERE folder_id = ? ORDER BY title, id", folder_id
        )
        return [_document(row) for row in rows]

    def advance(self, document_id: str, seen: int, now: int) -> Document:
        """Move on to the next version, unless the document is no longer at the one seen."""
        moved = self._db.run(
            "UPDATE documents SET version = version + 1, updated_at = ? "
            "WHERE id = ? AND version = ?",
            now,
            document_id,
            seen,
        )
        if not moved:
            raise EditConflict("the document has changed since it was opened")
        return self.get(document_id)

    def rename(self, document_id: str, title: str) -> Document:
        self._db.run("UPDATE documents SET title = ? WHERE id = ?", title, document_id)
        return self.get(document_id)

    def move(self, document_id: str, folder_id: str) -> Document:
        self._db.run("UPDATE documents SET folder_id = ? WHERE id = ?", folder_id, document_id)
        return self.get(document_id)

    def restrict(self, document_id: str, restricted: bool) -> None:
        """Choose whether people with access to the folder can open the document too."""
        self._db.run("UPDATE documents SET restricted = ? WHERE id = ?", restricted, document_id)

    def delete(self, document_id: str) -> None:
        self._db.run("DELETE FROM documents WHERE id = ?", document_id)
