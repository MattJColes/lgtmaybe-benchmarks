"""Publishes events."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from eventbox.clock import now_ms
from eventbox.db import Database
from eventbox.events import Event, EventStore


class Publisher:
    def __init__(
        self,
        db: Database,
        events: EventStore,
        clock: Callable[[], int] = now_ms,
    ) -> None:
        self._db = db
        self._events = events
        self._clock = clock

    def publish(self, workspace_id: str, key: str, type: str, data: dict[str, Any]) -> Event:
        """Store the event, or return the one already stored for this key."""
        with self._db.write() as conn:
            event, _ = self._events.record(conn, workspace_id, key, type, data, self._clock())
        return event
