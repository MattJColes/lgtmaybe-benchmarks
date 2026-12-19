"""Handlers for the event endpoints. The HTTP layer has already authenticated the user."""

from __future__ import annotations

from typing import Any

from eventbox.clock import iso
from eventbox.events import Event, EventStore
from eventbox.publishing import Publisher
from eventbox.workspaces import Workspaces


class EventApi:
    def __init__(self, workspaces: Workspaces, events: EventStore, publisher: Publisher) -> None:
        self._workspaces = workspaces
        self._events = events
        self._publisher = publisher

    def publish(
        self, user: str, workspace_id: str, key: str, type: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        self._workspaces.require(user, workspace_id)
        return _event_body(self._publisher.publish(workspace_id, key, type, data))

    def list_events(
        self, user: str, workspace_id: str, after: int = 0, limit: int = 50
    ) -> dict[str, Any]:
        """A page of events. Pass next_after as after to get the following page."""
        self._workspaces.require(user, workspace_id)
        page = self._events.page(workspace_id, after, limit)
        return {
            "events": [_event_body(event) for event in page.items],
            "next_after": page.next_after,
        }


def _event_body(event: Event) -> dict[str, Any]:
    return {
        "seq": event.seq,
        "id": event.id,
        "type": event.type,
        "data": event.data,
        "created_at": iso(event.created_ms),
    }
