"""Unpublished text, one draft for each person and document."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.clock import Clock
from docspace.errors import NotFound
from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Draft:
    document_id: str
    author_id: str
    body: str
    saved_at: int


class DraftStore:
    """Only a draft's author can see it, and it goes away with its document."""

    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock

    def write(self, document_id: str, author_id: str, body: str) -> Draft:
        """Keep the latest text of a draft in place of what was there.

        The editor calls this every few seconds while somebody types.
        """
        draft = Draft(document_id, author_id, body, self._clock.now())
        self._db.run(
            "INSERT INTO drafts (document_id, author_id, body, saved_at) "
            "VALUES (?, ?, ?, ?) ON CONFLICT (document_id, author_id) DO UPDATE SET "
            "body = excluded.body, saved_at = excluded.saved_at",
            draft.document_id,
            draft.author_id,
            draft.body,
            draft.saved_at,
        )
        return draft

    def get(self, document_id: str, author_id: str) -> Draft:
        row = self._db.one(
            "SELECT * FROM drafts WHERE document_id = ? AND author_id = ?", document_id, author_id
        )
        if row is None:
            raise NotFound("there is no draft of this document")
        return Draft(document_id, author_id, row["body"], row["saved_at"])

    def by_author(self, author_id: str) -> list[Draft]:
        """All of a person's drafts, the one they worked on last at the top."""
        rows = self._db.all(
            "SELECT * FROM drafts WHERE author_id = ? ORDER BY saved_at DESC, document_id",
            author_id,
        )
        return [Draft(row["document_id"], author_id, row["body"], row["saved_at"]) for row in rows]

    def discard(self, document_id: str, author_id: str) -> None:
        """Drop a draft if there is one."""
        self._db.run(
            "DELETE FROM drafts WHERE document_id = ? AND author_id = ?", document_id, author_id
        )
