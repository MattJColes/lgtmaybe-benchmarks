"""Webhook subscriptions: where a workspace wants its events sent."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from eventbox.clock import now_ms
from eventbox.db import Database
from eventbox.deliveries import hold, release
from eventbox.errors import Conflict, Invalid, NotFound
from eventbox.events import check_event_type
from eventbox.targets import parse_target

EVERY_TYPE = "*"
MAX_PER_WORKSPACE = 20
MAX_EVENT_TYPES = 50


@dataclass(frozen=True, slots=True)
class Subscription:
    id: str
    url: str
    event_types: tuple[str, ...]
    active: bool
    secret_version: int


class Subscriptions:
    def __init__(self, db: Database, clock: Callable[[], int] = now_ms) -> None:
        self._db = db
        self._clock = clock

    def create(self, workspace_id: str, url: str, event_types: list[str]) -> Subscription:
        parse_target(url)
        types = normal_types(event_types)
        with self._db.write() as conn:
            (count,) = conn.execute(
                "SELECT COUNT(*) FROM subscriptions WHERE workspace_id = ?", (workspace_id,)
            ).fetchone()
            if count >= MAX_PER_WORKSPACE:
                raise Conflict(f"a workspace can have {MAX_PER_WORKSPACE} webhooks")
            rows = conn.execute(
                "INSERT INTO subscriptions (id, workspace_id, url, event_types, created_ms)"
                " VALUES (?, ?, ?, ?, ?) RETURNING *",
                (uuid.uuid4().hex, workspace_id, url, json.dumps(types), self._clock()),
            ).fetchall()
        return _only(rows)

    def all(self, workspace_id: str) -> list[Subscription]:
        with self._db.read() as conn:
            return in_workspace(conn, workspace_id)

    def rotate_secret(self, workspace_id: str, subscription_id: str) -> Subscription:
        with self._db.write() as conn:
            rows = conn.execute(
                "UPDATE subscriptions SET secret_version = secret_version + 1, rotated_ms = ?"
                " WHERE workspace_id = ? AND id = ? RETURNING *",
                (self._clock(), workspace_id, subscription_id),
            ).fetchall()
        return _only(rows)

    def set_active(self, workspace_id: str, subscription_id: str, active: bool) -> Subscription:
        """Pause or resume a webhook.

        A pause holds the waiting deliveries. Events published during it are not queued.
        """
        with self._db.write() as conn:
            rows = conn.execute(
                "UPDATE subscriptions SET active = ? WHERE workspace_id = ? AND id = ? RETURNING *",
                (active, workspace_id, subscription_id),
            ).fetchall()
            subscription = _only(rows)
            if active:
                release(conn, subscription.id)
            else:
                hold(conn, subscription.id)
        return subscription

    def delete(self, workspace_id: str, subscription_id: str) -> None:
        """Delete a webhook along with its deliveries, dead letters and statistics."""
        with self._db.write() as conn:
            deleted = conn.execute(
                "DELETE FROM subscriptions WHERE workspace_id = ? AND id = ?",
                (workspace_id, subscription_id),
            ).rowcount
        if deleted == 0:
            raise NotFound("no such webhook")


def in_workspace(conn: sqlite3.Connection, workspace_id: str) -> list[Subscription]:
    """The workspace's webhooks, oldest first."""
    rows = conn.execute(
        "SELECT * FROM subscriptions WHERE workspace_id = ? ORDER BY created_ms, id",
        (workspace_id,),
    )
    return [_subscription_from(row) for row in rows]


def normal_types(event_types: list[str]) -> list[str]:
    """Check the event types and drop repeats. A single "*" stands for every type."""
    if not isinstance(event_types, list) or not 1 <= len(event_types) <= MAX_EVENT_TYPES:
        raise Invalid(f"choose 1 to {MAX_EVENT_TYPES} event types")
    if event_types == [EVERY_TYPE]:
        return event_types
    for event_type in event_types:
        check_event_type(event_type)
    return sorted(set(event_types))


def _only(rows: list[sqlite3.Row]) -> Subscription:
    if not rows:
        raise NotFound("no such webhook")
    return _subscription_from(rows[0])


def _subscription_from(row: sqlite3.Row) -> Subscription:
    return Subscription(
        id=row["id"],
        url=row["url"],
        event_types=tuple(json.loads(row["event_types"])),
        active=bool(row["active"]),
        secret_version=row["secret_version"],
    )
