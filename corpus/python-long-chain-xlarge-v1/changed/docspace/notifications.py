"""Watching documents, and the inbox of notices about them."""

from __future__ import annotations

import sqlite3
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import batched

from docspace.access.policy import AccessPolicy
from docspace.clock import Clock
from docspace.documents.store import Document, DocumentStore
from docspace.ids import new_id
from docspace.storage.database import Database, marks

LISTED = 200


class NoticeKind(StrEnum):
    EDITED = "edited"
    COMMENTED = "commented"
    SHARED = "shared"


@dataclass(frozen=True, slots=True)
class Notice:
    id: str
    kind: NoticeKind
    document: Document
    actor_id: str
    created_at: int
    read: bool


class Notifier:
    """Tells the people watching a document what others did to it, unless they muted that kind."""

    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock

    def watch(self, document_id: str, user_id: str) -> None:
        """Add a document to what a person hears about, and start their digests if need be.

        Their next digest covers the document for the same time as the others they watch, which
        can include changes from shortly before they started watching.
        """
        with self._db.transaction():
            self._db.run(
                "INSERT OR IGNORE INTO watchers (document_id, user_id) VALUES (?, ?)",
                document_id,
                user_id,
            )
            self._db.run(
                "INSERT OR IGNORE INTO digests (user_id, sent_through) VALUES (?, ?)",
                user_id,
                self._clock.now(),
            )

    def unwatch(self, document_id: str, user_id: str) -> None:
        self._db.run(
            "DELETE FROM watchers WHERE document_id = ? AND user_id = ?", document_id, user_id
        )

    def watchers(self, document_id: str) -> list[str]:
        rows = self._db.all(
            "SELECT user_id FROM watchers WHERE document_id = ? ORDER BY user_id", document_id
        )
        return [row["user_id"] for row in rows]

    def watched_by(self, user_id: str) -> list[str]:
        rows = self._db.all("SELECT document_id FROM watchers WHERE user_id = ?", user_id)
        return [row["document_id"] for row in rows]

    def tell_watchers(self, kind: NoticeKind, document: Document, actor_id: str) -> None:
        self.tell(self.watchers(document.id), kind, document, actor_id)

    def tell(
        self, user_ids: Iterable[str], kind: NoticeKind, document: Document, actor_id: str
    ) -> None:
        """Put a notice in each inbox except the actor's own and those that mute the kind.

        Until somebody reads a notice, more of the same kind about the same document bring it
        up to date instead of piling up. Who may see it is checked when the inbox is opened.
        """
        now = self._clock.now()
        rows = self._db.all("SELECT user_id FROM muted_notices WHERE kind = ?", kind)
        skipped = {actor_id, *(row["user_id"] for row in rows)}
        self._db.run_many(
            "INSERT INTO notices (id, user_id, kind, document_id, actor_id, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (user_id, document_id, kind) WHERE read_at IS NULL "
            "DO UPDATE SET actor_id = excluded.actor_id, created_at = excluded.created_at",
            [
                (new_id(), user_id, kind, document.id, actor_id, now)
                for user_id in user_ids
                if user_id not in skipped
            ],
        )


@dataclass(frozen=True, slots=True)
class Preferences:
    digests: bool
    muted: frozenset[NoticeKind]


class PreferenceStore:
    """What each person wants to be told. Without any choice they get everything."""

    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock

    def get(self, user_id: str) -> Preferences:
        digest = self._db.one("SELECT wanted FROM digests WHERE user_id = ?", user_id)
        muted = self._db.all("SELECT kind FROM muted_notices WHERE user_id = ?", user_id)
        return Preferences(
            digest is None or bool(digest["wanted"]),
            frozenset(NoticeKind(row["kind"]) for row in muted),
        )

    def set(self, user_id: str, preferences: Preferences) -> None:
        """Replace a person's choices.

        Turning digests back on starts them from now, so the first one is not about the whole
        time they were off.
        """
        with self._db.transaction():
            if preferences.digests != self.get(user_id).digests:
                self._db.run(
                    "INSERT INTO digests (user_id, sent_through, wanted) VALUES (?, ?, ?) "
                    "ON CONFLICT (user_id) DO UPDATE SET "
                    "sent_through = excluded.sent_through, wanted = excluded.wanted",
                    user_id,
                    self._clock.now(),
                    preferences.digests,
                )
            self._db.run("DELETE FROM muted_notices WHERE user_id = ?", user_id)
            self._db.run_many(
                "INSERT INTO muted_notices (user_id, kind) VALUES (?, ?)",
                [(user_id, kind) for kind in preferences.muted],
            )


class Inbox:
    """A person's latest notices, for documents they may still open."""

    def __init__(
        self, db: Database, clock: Clock, documents: DocumentStore, policy: AccessPolicy
    ) -> None:
        self._db = db
        self._clock = clock
        self._documents = documents
        self._policy = policy

    def notices(self, user_id: str, *, unread_only: bool = False) -> list[Notice]:
        """The person's latest notices, about documents they can open today.

        Access is checked before the list is cut off, so hidden notices never crowd out others.
        """
        rows = self._db.all(
            "SELECT * FROM notices WHERE user_id = ? AND (read_at IS NULL OR NOT ?) "
            "ORDER BY created_at DESC, id",
            user_id,
            unread_only,
        )
        shown: list[Notice] = []
        for some in batched(rows, LISTED):
            shown += self._visible(user_id, some)
            if len(shown) >= LISTED:
                break
        return shown[:LISTED]

    def _visible(self, user_id: str, rows: Sequence[sqlite3.Row]) -> list[Notice]:
        documents = {
            document.id: document
            for document in self._policy.readable(
                user_id, self._documents.many(row["document_id"] for row in rows)
            )
        }
        return [
            Notice(
                row["id"],
                NoticeKind(row["kind"]),
                documents[row["document_id"]],
                row["actor_id"],
                row["created_at"],
                row["read_at"] is not None,
            )
            for row in rows
            if row["document_id"] in documents
        ]

    def mark_read(self, user_id: str, notice_ids: Collection[str]) -> int:
        """Mark a person's own notices as read and return how many were unread."""
        return self._db.run(
            f"UPDATE notices SET read_at = ? WHERE id IN ({marks(notice_ids)}) "
            "AND user_id = ? AND read_at IS NULL",
            self._clock.now(),
            *notice_ids,
            user_id,
        )

    def forget_read_before(self, time: int) -> int:
        return self._db.run("DELETE FROM notices WHERE read_at < ?", time)
