"""Legal holds, which keep a document and all its versions as they are."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.clock import Clock
from docspace.errors import NotFound, OnHold
from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Hold:
    document_id: str
    placed_by: str
    reason: str
    placed_at: int


class HoldStore:
    """A held document can still be edited, because every version it ever had is kept."""

    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock

    def place(self, document_id: str, placed_by: str, reason: str) -> None:
        """Hold a document. Holding it again changes the reason but not since when."""
        self._db.run(
            "INSERT INTO holds (document_id, placed_by, reason, placed_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (document_id) DO UPDATE SET "
            "placed_by = excluded.placed_by, reason = excluded.reason",
            document_id,
            placed_by,
            reason,
            self._clock.now(),
        )

    def lift(self, document_id: str) -> None:
        if not self._db.run("DELETE FROM holds WHERE document_id = ?", document_id):
            raise NotFound("the document is not on hold")

    def all(self) -> list[Hold]:
        """Every hold, the oldest first."""
        rows = self._db.all("SELECT * FROM holds ORDER BY placed_at, document_id")
        return [
            Hold(row["document_id"], row["placed_by"], row["reason"], row["placed_at"])
            for row in rows
        ]

    def check(self, document_id: str) -> None:
        """Raise if the document must not be deleted."""
        if self._db.one("SELECT 1 FROM holds WHERE document_id = ?", document_id) is not None:
            raise OnHold("a legal hold keeps this document")
