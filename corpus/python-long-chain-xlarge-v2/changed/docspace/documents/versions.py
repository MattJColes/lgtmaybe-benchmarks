"""The saved versions of each document."""

from __future__ import annotations

import sqlite3
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from docspace.documents.store import Document
from docspace.errors import NotFound
from docspace.storage.blobs import BlobStore
from docspace.storage.database import Database, marks
from docspace.storage.quota import StorageUsage


@dataclass(frozen=True, slots=True)
class Version:
    document_id: str
    number: int
    digest: str
    author_id: str
    created_at: int
    authored_at: int
    label: str | None


@dataclass(frozen=True, slots=True)
class OldVersion:
    """A version the retention sweep looks at, with where its document is and whose it is."""

    version: Version
    folder_id: str
    owner_id: str


def _version(row: sqlite3.Row) -> Version:
    return Version(
        row["document_id"],
        row["number"],
        row["digest"],
        row["author_id"],
        row["created_at"],
        row["authored_at"],
        row["label"],
    )


class VersionStore:
    def __init__(self, db: Database, blobs: BlobStore, usage: StorageUsage) -> None:
        self._db = db
        self._blobs = blobs
        self._usage = usage

    def add(
        self, document: Document, body: str, author_id: str, now: int, authored_at: int
    ) -> None:
        """Keep text as the document's current version, at its owner's expense."""
        with self._db.transaction():
            blob = self._blobs.put(body)
            self._usage.charge(document.owner_id, blob.size)
            self._db.run(
                "INSERT INTO versions "
                "(document_id, number, digest, author_id, created_at, authored_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                document.id,
                document.version,
                blob.digest,
                author_id,
                now,
                authored_at,
            )

    def get(self, document_id: str, number: int) -> Version:
        row = self._db.one(
            "SELECT * FROM versions WHERE document_id = ? AND number = ?", document_id, number
        )
        if row is None:
            raise NotFound("there is no such version, or it is no longer kept")
        return _version(row)

    def body(self, document_id: str, number: int) -> str:
        return self._blobs.read(self.get(document_id, number).digest)

    def current_bodies(self, document_ids: Collection[str]) -> dict[str, str]:
        """The latest text of several documents at once."""
        rows = self._db.all(
            "SELECT documents.id, blobs.body FROM documents "
            "JOIN versions ON versions.document_id = documents.id "
            "AND versions.number = documents.version "
            "JOIN blobs ON blobs.digest = versions.digest "
            f"WHERE documents.id IN ({marks(document_ids)})",
            *document_ids,
        )
        return {row["id"]: row["body"] for row in rows}

    def page(self, document_id: str, before: int, limit: int) -> list[Version]:
        """Versions below a number, with the highest number first."""
        rows = self._db.all(
            "SELECT * FROM versions WHERE document_id = ? AND number < ? "
            "ORDER BY number DESC LIMIT ?",
            document_id,
            before,
            limit,
        )
        return [_version(row) for row in rows]

    def number_at(self, document_id: str, time: int) -> int:
        """The number of the latest version there was at a time, or 0 if none is kept."""
        row = self._db.one(
            "SELECT MAX(number) AS number FROM versions WHERE document_id = ? AND created_at <= ?",
            document_id,
            time,
        )
        return 0 if row is None or row["number"] is None else int(row["number"])

    def of_document(self, document_id: str) -> list[Version]:
        rows = self._db.all(
            "SELECT * FROM versions WHERE document_id = ? ORDER BY number", document_id
        )
        return [_version(row) for row in rows]

    def set_label(self, document_id: str, number: int, label: str | None) -> None:
        """Name a version, or take its name away."""
        changed = self._db.run(
            "UPDATE versions SET label = ? WHERE document_id = ? AND number = ?",
            label,
            document_id,
            number,
        )
        if not changed:
            raise NotFound("there is no such version, or it is no longer kept")

    def newest_of_each(self) -> frozenset[tuple[str, int]]:
        """The document id and number of every document's newest version."""
        rows = self._db.all(
            "SELECT document_id, number FROM ("
            "  SELECT document_id, number, ROW_NUMBER() OVER ("
            "    PARTITION BY document_id ORDER BY authored_at DESC, number DESC"
            "  ) AS place FROM versions"
            ") WHERE place = 1"
        )
        return frozenset((row["document_id"], row["number"]) for row in rows)

    def written_before(self, cutoff: int) -> list[OldVersion]:
        """Every unnamed version whose text is from before a time, grouped by document."""
        rows = self._db.all(
            "SELECT versions.*, documents.folder_id, documents.owner_id FROM versions "
            "JOIN documents ON documents.id = versions.document_id "
            "WHERE versions.authored_at < ? AND versions.label IS NULL "
            "ORDER BY versions.document_id, versions.number",
            cutoff,
        )
        return [OldVersion(_version(row), row["folder_id"], row["owner_id"]) for row in rows]

    def delete(self, owner_id: str, versions: Sequence[Version]) -> None:
        """Remove versions of one owner's documents and give back the storage they took."""
        with self._db.transaction():
            self._db.run_many(
                "DELETE FROM versions WHERE document_id = ? AND number = ?",
                [(version.document_id, version.number) for version in versions],
            )
            freed = sum(self._blobs.release(version.digest) for version in versions)
            self._usage.credit(owner_id, freed)
