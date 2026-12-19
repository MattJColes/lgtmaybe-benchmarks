"""Reporting windows, given as UTC days."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from eventbox.errors import Invalid

# Finished deliveries are kept for longer than this, so a report never outlives its data.
MAX_AGE_DAYS = 30


@dataclass(frozen=True, slots=True)
class Window:
    start_ms: int
    end_ms: int


def parse_window(first: str, last: str, now_ms: int) -> Window:
    """Turn the first and last day of a report into a window that covers both."""
    first_day, last_day = _parse_day(first), _parse_day(last)
    today = datetime.fromtimestamp(now_ms / 1000, UTC).date()
    if not today - timedelta(days=MAX_AGE_DAYS) <= first_day <= last_day <= today:
        raise Invalid(f"choose days in order, within the last {MAX_AGE_DAYS} days")
    return Window(_midnight_ms(first_day), _midnight_ms(last_day + timedelta(days=1)))


def _parse_day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError) as error:
        raise Invalid("days look like 2026-03-31") from error


def _midnight_ms(day: date) -> int:
    return int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp()) * 1000
