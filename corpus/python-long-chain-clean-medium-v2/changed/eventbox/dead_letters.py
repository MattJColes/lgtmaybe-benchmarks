"""Deliveries that were given up, and how to send them again."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from eventbox.clock import iso, now_ms
from eventbox.db import Database
from eventbox.errors import NotFound
from eventbox.paging import Page, check_position, cut_page
from eventbox.workspaces import Role, Workspaces


@dataclass(frozen=True, slots=True)
class DeadLetter:
    id: str
    subscription_id: str
    event_id: str
    event_type: str
    attempts: int
    error: str
    died_at: str


class DeadLetters:
    """Open to the workspace's admins only."""

    def __init__(
        self, db: Database, workspaces: Workspaces, clock: Callable[[], int] = now_ms
    ) -> None:
        self._db = db
        self._workspaces = workspaces
        self._clock = clock

    def page(
        self, user: str, workspace_id: str, after: int = 0, limit: int = 50
    ) -> Page[DeadLetter]:
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        check_position(after, limit)
        with self._db.read() as conn:
            rows = conn.execute(
                "SELECT d.*, e.id AS event_id, e.type AS event_type"
                " FROM deliveries d JOIN events e ON e.seq = d.event_seq"
                " WHERE d.workspace_id = ? AND d.state = 'dead' AND d.seq > ?"
                " ORDER BY d.seq LIMIT ?",
                (workspace_id, after, limit + 1),
            ).fetchall()
        return cut_page(rows, limit, _dead_letter_from)

    def replay(self, user: str, workspace_id: str, delivery_id: str) -> None:
        """Start a new round of attempts, which waits if the webhook is paused.

        The delivery keeps its id. The receiver may have handled an attempt that looked
        failed to us, and the id lets it recognise the repeat.
        """
        self._workspaces.require(user, workspace_id, Role.ADMIN)
        with self._db.write() as conn:
            replayed = conn.execute(
                "UPDATE deliveries SET attempts = 0, due_ms = ?, finished_ms = NULL, state = ("
                " SELECT CASE active WHEN 1 THEN 'pending' ELSE 'held' END"
                " FROM subscriptions WHERE subscriptions.id = deliveries.subscription_id)"
                " WHERE id = ? AND workspace_id = ? AND state = 'dead'",
                (self._clock(), delivery_id, workspace_id),
            ).rowcount
        if replayed == 0:
            raise NotFound("no such dead letter")


def _dead_letter_from(row: sqlite3.Row) -> DeadLetter:
    return DeadLetter(
        id=row["id"],
        subscription_id=row["subscription_id"],
        event_id=row["event_id"],
        event_type=row["event_type"],
        attempts=row["attempts"],
        error=row["last_error"],
        died_at=iso(row["finished_ms"]),
    )
