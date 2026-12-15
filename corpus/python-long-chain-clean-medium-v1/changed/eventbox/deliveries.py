"""The delivery queue: one row for each event and webhook.

A delivery is pending until it is delivered or dead. While its webhook is paused, it is
held instead. A claim pushes the due time past the longest possible attempt, so if the
worker stops, the delivery becomes due again by itself.
"""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from eventbox.clock import now_ms
from eventbox.db import Database
from eventbox.events import Event, event_from
from eventbox.retry import MAX_ATTEMPTS

LEASE_MS = 5 * 60 * 1000
RETENTION_MS = 35 * 24 * 60 * 60 * 1000


@dataclass(frozen=True, slots=True)
class Claim:
    """A delivery that one worker may attempt now."""

    id: str
    token: str
    # Includes the attempt this claim is for.
    attempts: int
    subscription_id: str
    url: str
    secret_version: int
    rotated_ms: int | None
    event: Event


class Deliveries:
    def __init__(self, db: Database, clock: Callable[[], int] = now_ms) -> None:
        self._db = db
        self._clock = clock

    def claim(self) -> Claim | None:
        """Take the delivery that has been due longest, or None if nothing is due.

        Any that ran out of attempts on the way are retired singly. They are rare, as a worker
        has to stop during the last attempt to leave one.
        """
        now = self._clock()
        with self._db.write() as conn:
            while (row := _next_due(conn, now)) is not None:
                if row["attempts"] >= MAX_ATTEMPTS:
                    conn.execute(
                        "UPDATE deliveries SET state = 'dead', finished_ms = ?,"
                        " claim_token = NULL, last_error = ? WHERE seq = ?",
                        (now, "the last attempt ended without a result", row["seq"]),
                    )
                    continue
                token = uuid.uuid4().hex
                conn.execute(
                    "UPDATE deliveries SET attempts = attempts + 1, due_ms = ?, claim_token = ?"
                    " WHERE seq = ?",
                    (now + LEASE_MS, token, row["seq"]),
                )
                return _claim_from(conn, row, token)
        return None

    def succeed(self, claim: Claim) -> bool:
        """Record a success. Like the other results, False means the claim had lapsed."""
        return self._finish(claim, "delivered", None)

    def bury(self, claim: Claim, error: str) -> bool:
        """Move the delivery to the dead-letter list."""
        return self._finish(claim, "dead", error)

    def reschedule(self, claim: Claim, wait: float, error: str) -> bool:
        """Make the delivery due again after the wait. It stays held if it was paused."""
        due_ms = self._clock() + round(wait * 1000)
        with self._db.write() as conn:
            changed = conn.execute(
                "UPDATE deliveries SET due_ms = ?, claim_token = NULL, last_error = ?"
                " WHERE id = ? AND claim_token = ?",
                (due_ms, error, claim.id, claim.token),
            ).rowcount
        return changed == 1

    def _finish(self, claim: Claim, state: str, error: str | None) -> bool:
        with self._db.write() as conn:
            changed = conn.execute(
                "UPDATE deliveries SET state = ?, finished_ms = ?, claim_token = NULL,"
                " last_error = ? WHERE id = ? AND claim_token = ?",
                (state, self._clock(), error, claim.id, claim.token),
            ).rowcount
        return changed == 1

    def prune(self) -> int:
        """Delete the deliveries that finished before the retention period."""
        with self._db.write() as conn:
            return conn.execute(
                "DELETE FROM deliveries WHERE finished_ms < ?", (self._clock() - RETENTION_MS,)
            ).rowcount


def enqueue(conn: sqlite3.Connection, event: Event, subscription_ids: tuple[str, ...]) -> None:
    """Queue an event for each webhook, inside the transaction that stores the event."""
    created = event.created_ms
    conn.executemany(
        "INSERT INTO deliveries"
        " (id, workspace_id, subscription_id, event_seq, due_ms, created_ms)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [
            (uuid.uuid4().hex, event.workspace_id, subscription_id, event.seq, created, created)
            for subscription_id in subscription_ids
        ],
    )


def hold(conn: sqlite3.Connection, subscription_id: str) -> None:
    conn.execute(
        "UPDATE deliveries SET state = 'held' WHERE subscription_id = ? AND state = 'pending'",
        (subscription_id,),
    )


def release(conn: sqlite3.Connection, subscription_id: str) -> None:
    conn.execute(
        "UPDATE deliveries SET state = 'pending' WHERE subscription_id = ? AND state = 'held'",
        (subscription_id,),
    )


def _next_due(conn: sqlite3.Connection, now: int) -> sqlite3.Row | None:
    row: sqlite3.Row | None = conn.execute(
        "SELECT * FROM deliveries WHERE state = 'pending' AND due_ms <= ?"
        " ORDER BY due_ms, seq LIMIT 1",
        (now,),
    ).fetchone()
    return row


def _claim_from(conn: sqlite3.Connection, row: sqlite3.Row, token: str) -> Claim:
    event = conn.execute("SELECT * FROM events WHERE seq = ?", (row["event_seq"],)).fetchone()
    webhook = conn.execute(
        "SELECT url, secret_version, rotated_ms FROM subscriptions WHERE id = ?",
        (row["subscription_id"],),
    ).fetchone()
    return Claim(
        id=row["id"],
        token=token,
        attempts=row["attempts"] + 1,
        subscription_id=row["subscription_id"],
        url=webhook["url"],
        secret_version=webhook["secret_version"],
        rotated_ms=webhook["rotated_ms"],
        event=event_from(event),
    )
