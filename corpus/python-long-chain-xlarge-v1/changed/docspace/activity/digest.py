"""Emails that sum up what happened to the documents somebody watches."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Protocol

from docspace.access.policy import AccessPolicy
from docspace.activity.events import Event, EventKind, EventLog
from docspace.activity.grouping import by_document
from docspace.clock import Clock
from docspace.documents.store import DocumentStore
from docspace.jobs import DAY
from docspace.storage.database import Database
from docspace.users import UserStore

logger = logging.getLogger(__name__)

_DONE = {
    EventKind.CREATED: "created",
    EventKind.SAVED: "edited",
    EventKind.RESTORED: "restored to an earlier version",
    EventKind.RENAMED: "renamed",
    EventKind.MOVED: "moved",
    EventKind.COMMENTED: "commented on",
    EventKind.SHARED: "shared",
}


class MailFailed(Exception):
    """The mail server did not confirm that it took the message."""


class Mailer(Protocol):
    def send(self, to: str, subject: str, text: str) -> None:
        """Send one message, or raise MailFailed."""


def headline(title: str, events: Sequence[Event], names: dict[str, str]) -> str:
    """One line about a document: how much happened to it, and what happened last."""
    last = events[-1]
    when = datetime.fromtimestamp(last.at // 1_000, UTC)
    count = f"{len(events)} updates" if len(events) > 1 else "1 update"
    return (
        f"{title}: {count}, last {_DONE[last.kind]} by {names[last.actor_id]} "
        f"on {when:%d %B at %H:%M} UTC"
    )


class DigestService:
    def __init__(
        self,
        db: Database,
        clock: Clock,
        users: UserStore,
        documents: DocumentStore,
        log: EventLog,
        policy: AccessPolicy,
        mailer: Mailer,
    ) -> None:
        self._db = db
        self._clock = clock
        self._users = users
        self._documents = documents
        self._log = log
        self._policy = policy
        self._mailer = mailer

    def lines(self, user_id: str, since: int, until: int) -> list[str]:
        """The digest for a stretch of time, leaving out what the person can no longer open.

        Each entry is folded onto one line, as titles from before that was checked may not be.
        """
        events = self._log.for_watcher(user_id, since, until)
        grouped = by_document(events)
        names = {
            user.id: user.name
            for user in self._users.many(event.actor_id for event in events).values()
        }
        return [
            " ".join(headline(document.title, grouped[document.id], names).split())
            for document in self._policy.readable(user_id, self._documents.many(grouped))
        ]

    def send_due(self) -> int:
        """Email everyone whose last digest is at least a day old, and return how many were sent.

        A digest the mail server does not confirm is tried again next time. The person may
        then get it twice, which is better than missing it.
        """
        now = self._clock.now()
        sent = 0
        for row in self._db.all(
            "SELECT users.id, users.email, digests.sent_through FROM digests "
            "JOIN users ON users.id = digests.user_id "
            "WHERE digests.wanted AND digests.sent_through <= ?",
            self._clock.ago(DAY),
        ):
            lines = self.lines(row["id"], row["sent_through"], now)
            if lines:
                try:
                    self._mailer.send(row["email"], "Your documents", "\n".join(lines))
                except MailFailed:
                    logger.warning("digest for user %s was not confirmed", row["id"])
                    continue
                sent += 1
            self._db.run("UPDATE digests SET sent_through = ? WHERE user_id = ?", now, row["id"])
        return sent
