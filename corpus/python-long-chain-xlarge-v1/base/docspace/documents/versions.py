"""The saved versions of each document."""

from __future__ import annotations

from docspace.storage.blobs import BlobStore
from docspace.storage.database import Database


class VersionStore:
    def __init__(self, db: Database, blobs: BlobStore) -> None:
        self._db = db
        self._blobs = blobs

    def add(self, document_id: str, number: int, body: str, author_id: str, now: int) -> None:
        self._db.run(
            "INSERT INTO versions (document_id, number, digest, author_id, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            document_id,
            number,
            self._blobs.put(body),
            author_id,
            now,
        )

    def body(self, document_id: str, number: int) -> str:
        row = self._db.one(
            "SELECT digest FROM versions WHERE document_id = ? AND number = ?",
            document_id,
            number,
        )
        if row is None:
            raise KeyError((document_id, number))
        return self._blobs.read(row["digest"])
