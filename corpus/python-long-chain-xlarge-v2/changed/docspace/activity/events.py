"""The log of what people did."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from enum import StrEnum

from docspace.storage.database import Database

PAST_THE_LATEST = 2**63 - 1


class EventKind(StrEnum):
    CREATED = "created"
    SAVED = "saved"
    RESTORED = "restored"
    RENAMED = "renamed"
    MOVED = "moved"
    DELETED = "deleted"
    COMMENTED = "commented"
    SHARED = "shared"


@dataclass(frozen=True, slots=True)
class NewEvent:
    """Something that happened to a folder, or to a document if document_id is given."""

    kind: EventKind
    actor_id: str
    scope: str
    title: str
    document_id: str | None = None
    version: int = 0


@dataclass(frozen=True, slots=True)
class Event:
    seq: int
    kind: EventKind
    actor_id: str
    scope: str
    document_id: str | None
    title: str
    version: int
    at: int


def _event(row: sqlite3.Row) -> Event:
    return Event(
        row["seq"],
        EventKind(row["kind"]),
        row["actor_id"],
        row["scope"],
        row["document_id"],
        row["title"],
        row["version"],
        row["at"],
    )


class EventLog:
    def __init__(self, db: Database) -> None:
        self._db = db

    def append(self, event: NewEvent, now: int) -> None:
        self._db.run(
            "INSERT INTO events (kind, actor_id, scope, document_id, title, version, at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            event.kind,
            event.actor_id,
            event.scope,
            event.document_id,
            event.title,
            event.version,
            now,
        )

    def page(self, before: int | None, limit: int) -> list[Event]:
        """Events below a sequence number, or from the latest, going back in time."""
        rows = self._db.all(
            "SELECT * FROM events WHERE seq < ? ORDER BY seq DESC LIMIT ?",
            PAST_THE_LATEST if before is None else before,
            limit,
        )
        return [_event(row) for row in rows]

    def about(self, document_id: str, before: int | None, limit: int) -> list[Event]:
        """The same for a single document."""
        rows = self._db.all(
            "SELECT * FROM events WHERE document_id = ? AND seq < ? ORDER BY seq DESC LIMIT ?",
            document_id,
            PAST_THE_LATEST if before is None else before,
            limit,
        )
        return [_event(row) for row in rows]

    def for_watcher(self, user_id: str, since: int, until: int) -> list[Event]:
        """What others did to the documents a person watches, oldest first.

        The time until is left for the next call, which starts from it.
        """
        rows = self._db.all(
            "SELECT events.* FROM events "
            "JOIN watchers ON watchers.document_id = events.document_id "
            "WHERE watchers.user_id = ? AND events.actor_id != ? "
            "AND events.at >= ? AND events.at < ? ORDER BY events.seq",
            user_id,
            user_id,
            since,
            until,
        )
        return [_event(row) for row in rows]

    def forget_before(self, time: int) -> int:
        return self._db.run("DELETE FROM events WHERE at < ?", time)
