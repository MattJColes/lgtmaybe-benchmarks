"""Published events."""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from dataclasses import dataclass
from typing import Any

from eventbox.db import Database
from eventbox.errors import Conflict, Invalid
from eventbox.paging import Page, check_position, cut_page

EVENT_TYPE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z0-9_]+)*")
KEY = re.compile(r"[\x21-\x7e]{1,100}")
MAX_TYPE_LENGTH = 100
MAX_DATA_BYTES = 64 * 1024


@dataclass(frozen=True, slots=True)
class Event:
    seq: int
    id: str
    workspace_id: str
    type: str
    data: dict[str, Any]
    created_ms: int


class EventStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    def record(
        self,
        conn: sqlite3.Connection,
        workspace_id: str,
        key: str,
        type: str,
        data: dict[str, Any],
        now: int,
    ) -> tuple[Event, bool]:
        """Store an event once per key, inside the caller's write transaction.

        Repeating the same request returns the stored event. The flag tells whether this
        call stored it.
        """
        check_event_type(type)
        if not isinstance(key, str) or not KEY.fullmatch(key):
            raise Invalid("key must have 1 to 100 printable ASCII characters without spaces")
        encoded = encode_data(data)
        inserted = conn.execute(
            "INSERT INTO events (id, workspace_id, key, type, data, created_ms)"
            " VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (workspace_id, key) DO NOTHING",
            (uuid.uuid4().hex, workspace_id, key, type, encoded, now),
        ).rowcount
        row = conn.execute(
            "SELECT * FROM events WHERE workspace_id = ? AND key = ?", (workspace_id, key)
        ).fetchone()
        if (row["type"], row["data"]) != (type, encoded):
            raise Conflict("this key was used for a different event")
        return event_from(row), inserted == 1

    def page(self, workspace_id: str, after: int = 0, limit: int = 50) -> Page[Event]:
        """Return the events that follow a sequence number, oldest first."""
        check_position(after, limit)
        with self._db.read() as conn:
            rows = conn.execute(
                "SELECT * FROM events WHERE workspace_id = ? AND seq > ? ORDER BY seq LIMIT ?",
                (workspace_id, after, limit + 1),
            ).fetchall()
        return cut_page(rows, limit, event_from)


def check_event_type(type: str) -> None:
    if not isinstance(type, str) or len(type) > MAX_TYPE_LENGTH or not EVENT_TYPE.fullmatch(type):
        raise Invalid("event types look like order.created")


def encode_data(data: dict[str, Any]) -> str:
    """Encode with sorted keys, so equal data always gives equal text."""
    if not isinstance(data, dict):
        raise Invalid("data must be an object")
    try:
        encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
        # Webhook bodies nest the data one level deeper, which must not reach the depth limit.
        json.dumps([data])
    except (TypeError, ValueError, RecursionError) as error:
        raise Invalid("data must be valid JSON") from error
    if len(encoded) > MAX_DATA_BYTES:
        raise Invalid(f"data must be at most {MAX_DATA_BYTES} bytes of JSON")
    return encoded


def event_from(row: sqlite3.Row) -> Event:
    return Event(
        seq=row["seq"],
        id=row["id"],
        workspace_id=row["workspace_id"],
        type=row["type"],
        data=json.loads(row["data"]),
        created_ms=row["created_ms"],
    )
