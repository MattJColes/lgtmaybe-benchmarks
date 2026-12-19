"""Documents, without their text."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from docspace.errors import EditConflict, NotFound
from docspace.ids import new_id
from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Document:
    id: str
    folder_id: str
    owner_id: str
    title: str
    version: int
    updated_at: int


def _document(row: sqlite3.Row) -> Document:
    return Document(
        row["id"],
        row["folder_id"],
        row["owner_id"],
        row["title"],
        row["version"],
        row["updated_at"],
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
        row = self._db.one("SELECT * FROM documents WHERE id = ?", document_id)
        if row is None:
            raise NotFound("no such document")
        return _document(row)

    def in_folder(self, folder_id: str) -> list[Document]:
        rows = self._db.all(
            "SELECT * FROM documents WHERE folder_id = ? ORDER BY title, id", folder_id
        )
        return [_document(row) for row in rows]

    def update(self, document_id: str, expected: int, now: int) -> Document:
        """Move on to the next version, unless someone else already has."""
        changed = self._db.run(
            "UPDATE documents SET version = version + 1, updated_at = ? "
            "WHERE id = ? AND version = ?",
            now,
            document_id,
            expected,
        )
        if not changed:
            raise EditConflict("the document has changed since it was opened")
        return self.get(document_id)

    def delete(self, document_id: str) -> None:
        self._db.run("DELETE FROM documents WHERE id = ?", document_id)
