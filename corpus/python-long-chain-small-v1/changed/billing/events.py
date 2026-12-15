"""Usage events and the store that keeps them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date


class StoreBusy(Exception):
    """A day is being compacted; try again shortly."""


@dataclass(frozen=True, slots=True)
class UsageEvent:
    id: str
    account_id: str
    project: str
    meter: str
    day: date
    units: int


class EventStore:
    """Events partitioned by account, then by day."""

    def __init__(self) -> None:
        self._accounts: dict[str, dict[date, dict[str, UsageEvent]]] = {}
        self._compacting: set[date] = set()

    def start_compaction(self, day: date) -> None:
        self._compacting.add(day)

    def finish_compaction(self, day: date) -> None:
        self._compacting.discard(day)

    def append(self, events: Iterable[UsageEvent]) -> None:
        """Write events in order, skipping any already stored.

        Raises StoreBusy on reaching a day that is being compacted.
        """
        for event in events:
            if event.day in self._compacting:
                raise StoreBusy(event.day.isoformat())
            days = self._accounts.setdefault(event.account_id, {})
            partition = days.setdefault(event.day, {})
            partition.setdefault(event.id, event)

    def between(self, account_id: str, start: date, end: date) -> list[UsageEvent]:
        """The account's events for a range of days, oldest first."""
        days = self._accounts.get(account_id, {})
        return [
            event for day in sorted(days) if start <= day < end for event in days[day].values()
        ]
