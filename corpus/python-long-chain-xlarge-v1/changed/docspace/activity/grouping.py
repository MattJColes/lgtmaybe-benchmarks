"""Arranges events for people to read."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime
from itertools import groupby

from docspace.activity.events import Event


def by_document(events: Iterable[Event]) -> dict[str, list[Event]]:
    """Each document's events, with everything about one version side by side."""
    about = [(event.document_id, event.version, event) for event in events if event.document_id]
    about.sort(key=lambda item: item[:2])
    return {
        document_id: [event for _, _, event in group]
        for document_id, group in groupby(about, key=lambda item: item[0])
    }


def by_day(events: Iterable[Event]) -> dict[date, list[Event]]:
    """Events under the UTC day they happened on, keeping the order they came in."""
    days: dict[date, list[Event]] = {}
    for event in events:
        day = datetime.fromtimestamp(event.at // 1_000, UTC).date()
        days.setdefault(day, []).append(event)
    return days
