"""The delivery report that a workspace sees for its webhooks."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from eventbox.clock import now_ms
from eventbox.db import Database
from eventbox.stats import Counts, StatsRow, load_stats
from eventbox.subscriptions import in_workspace
from eventbox.targets import parse_target
from eventbox.windows import parse_window


class Reports:
    def __init__(self, db: Database, clock: Callable[[], int] = now_ms) -> None:
        self._db = db
        self._clock = clock

    def build(self, workspace_id: str, first: str, last: str) -> dict[str, Any]:
        """Report on the events published from the first day to the last."""
        window = parse_window(first, last, self._clock())
        with self._db.read() as conn:
            subscriptions = in_workspace(conn, workspace_id)
            table = load_stats(conn, workspace_id, window)
        shares = failure_shares(table.webhook_rows())
        return {
            "webhooks": [
                {
                    "id": subscription.id,
                    "host": parse_target(subscription.url).host,
                    **_figures(table.counts(subscription.id)),
                    "failure_share": shares.get(subscription.id, 0.0),
                }
                for subscription in subscriptions
            ],
            "total": _figures(table.counts(None)),
        }


def failure_shares(rows: list[StatsRow]) -> dict[str | None, float]:
    """How much of all dead deliveries each row accounts for, from 0 to 1."""
    dead = sum(row.counts.dead for row in rows)
    if dead == 0:
        return {}
    return {row.subscription_id: row.counts.dead / dead for row in rows}


def _figures(counts: Counts) -> dict[str, Any]:
    finished = counts.delivered + counts.dead
    return {
        "delivered": counts.delivered,
        "dead": counts.dead,
        "waiting": counts.waiting,
        "success_rate": counts.delivered / finished if finished else None,
    }
