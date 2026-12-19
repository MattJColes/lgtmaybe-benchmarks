"""Monthly usage per project, saved for the dashboard and invoices."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from billing.events import EventStore
from billing.periods import Period


@dataclass(frozen=True, slots=True)
class UsageRow:
    meter: str
    project: str | None
    units: int


def build_rows(events: EventStore, account_id: str, period: Period) -> list[UsageRow]:
    """Add up the period's events by meter and project."""
    by_project: Counter[tuple[str, str]] = Counter()
    for event in events.between(account_id, period.start, period.end):
        by_project[event.meter, event.project] += event.units
    return [
        UsageRow(meter, project, units) for (meter, project), units in sorted(by_project.items())
    ]


def with_headline_rows(rows: list[UsageRow]) -> list[UsageRow]:
    """Put a row for the whole account, with no project, ahead of each meter's projects."""
    totals: Counter[str] = Counter()
    for row in rows:
        totals[row.meter] += row.units
    headlines = [UsageRow(meter, None, units) for meter, units in sorted(totals.items())]
    return sorted(headlines + rows, key=lambda row: (row.meter, row.project or ""))


class UsageBook:
    """Saved usage rows by account and month."""

    def __init__(self, events: EventStore) -> None:
        self._events = events
        self._rows: dict[tuple[str, str], list[UsageRow]] = {}

    def refresh(self, account_id: str, period: Period) -> None:
        rows = build_rows(self._events, account_id, period)
        self._rows[account_id, period.key] = with_headline_rows(rows)

    def rows(self, account_id: str, period: Period) -> list[UsageRow]:
        """The account's saved usage for the period, ordered for display."""
        return list(self._rows.get((account_id, period.key), []))

    def account_units(self, account_id: str, period: Period) -> dict[str, int]:
        """Units used across the account, by meter."""
        rows = self.rows(account_id, period)
        return {row.meter: row.units for row in rows if row.project is None}
