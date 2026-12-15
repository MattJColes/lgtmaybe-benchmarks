"""Delivery statistics for a reporting window."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from eventbox.windows import Window


@dataclass(frozen=True, slots=True)
class Counts:
    """Deliveries by their present state."""

    delivered: int = 0
    dead: int = 0
    waiting: int = 0


@dataclass(frozen=True, slots=True)
class StatsRow:
    # None for the row that covers the whole workspace.
    subscription_id: str | None
    counts: Counts


class StatsTable:
    def __init__(self, rows: list[StatsRow]) -> None:
        self.rows = rows
        self._by_subscription = {row.subscription_id: row.counts for row in rows}

    def webhook_rows(self) -> list[StatsRow]:
        return [row for row in self.rows if row.subscription_id is not None]

    def counts(self, subscription_id: str | None) -> Counts:
        return self._by_subscription.get(subscription_id, Counts())


def load_stats(conn: sqlite3.Connection, workspace_id: str, window: Window) -> StatsTable:
    """Count the deliveries created in the window, by webhook and for the workspace."""
    found = conn.execute(
        "SELECT subscription_id,"
        " SUM(state = 'delivered') AS delivered,"
        " SUM(state = 'dead') AS dead,"
        " SUM(state IN ('pending', 'held')) AS waiting"
        " FROM deliveries WHERE workspace_id = ? AND created_ms >= ? AND created_ms < ?"
        " GROUP BY subscription_id",
        (workspace_id, window.start_ms, window.end_ms),
    )
    rows = [
        StatsRow(row["subscription_id"], Counts(row["delivered"], row["dead"], row["waiting"]))
        for row in found
    ]
    return StatsTable([StatsRow(None, _add_up(rows)), *rows])


def _add_up(rows: list[StatsRow]) -> Counts:
    return Counts(
        delivered=sum(row.counts.delivered for row in rows),
        dead=sum(row.counts.dead for row in rows),
        waiting=sum(row.counts.waiting for row in rows),
    )
