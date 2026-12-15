"""Finds the webhooks that want an event."""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass

from eventbox.subscriptions import EVERY_TYPE, in_workspace

MAX_CACHED_WORKSPACES = 1_000


@dataclass(frozen=True, slots=True)
class Routes:
    revision: int
    by_type: dict[str, tuple[str, ...]]

    def matching(self, event_type: str) -> tuple[str, ...]:
        return self.by_type.get(event_type, ()) + self.by_type.get(EVERY_TYPE, ())


class Router:
    """Keeps each workspace's routes in memory for as long as their revision is current."""

    def __init__(self) -> None:
        self._cached: dict[str, Routes] = {}

    def matching(
        self, conn: sqlite3.Connection, workspace_id: str, event_type: str
    ) -> tuple[str, ...]:
        """The ids of the active webhooks for this event type."""
        row = conn.execute(
            "SELECT revision FROM route_revisions WHERE workspace_id = ?", (workspace_id,)
        ).fetchone()
        revision = 0 if row is None else row["revision"]
        routes = self._cached.get(workspace_id)
        if routes is None or routes.revision != revision:
            routes = _load(conn, workspace_id, revision)
            if len(self._cached) >= MAX_CACHED_WORKSPACES:
                self._cached.clear()
            self._cached[workspace_id] = routes
        return routes.matching(event_type)


def _load(conn: sqlite3.Connection, workspace_id: str, revision: int) -> Routes:
    by_type: defaultdict[str, list[str]] = defaultdict(list)
    for subscription in in_workspace(conn, workspace_id):
        if subscription.active:
            for event_type in subscription.event_types:
                by_type[event_type].append(subscription.id)
    return Routes(revision, {event_type: tuple(ids) for event_type, ids in by_type.items()})
