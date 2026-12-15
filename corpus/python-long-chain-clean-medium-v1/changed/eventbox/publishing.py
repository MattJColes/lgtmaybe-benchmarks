"""Publishes an event and queues its deliveries together."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from eventbox.clock import now_ms
from eventbox.db import Database
from eventbox.deliveries import enqueue
from eventbox.events import Event, EventStore
from eventbox.routing import Router


class Publisher:
    def __init__(
        self,
        db: Database,
        events: EventStore,
        router: Router,
        clock: Callable[[], int] = now_ms,
    ) -> None:
        self._db = db
        self._events = events
        self._router = router
        self._clock = clock

    def publish(self, workspace_id: str, key: str, type: str, data: dict[str, Any]) -> Event:
        """Store the event and queue it for each matching webhook, or do neither."""
        with self._db.write() as conn:
            event, is_new = self._events.record(conn, workspace_id, key, type, data, self._clock())
            if is_new:
                matching = self._router.matching(conn, workspace_id, event.type)
                enqueue(conn, event, matching)
        return event
