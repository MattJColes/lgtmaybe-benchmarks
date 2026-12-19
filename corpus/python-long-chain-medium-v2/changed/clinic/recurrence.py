"""Repeating visits."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

MAX_WEEKS_APART = 12
MAX_VISITS = 52


@dataclass(frozen=True, slots=True)
class Weekly:
    """A run of visits that are a whole number of weeks apart."""

    first: datetime
    every: int
    count: int

    def __post_init__(self) -> None:
        if not 1 <= self.every <= MAX_WEEKS_APART:
            raise ValueError(f"visits must be from 1 to {MAX_WEEKS_APART} weeks apart")
        if not 2 <= self.count <= MAX_VISITS:
            raise ValueError(f"a series must have from 2 to {MAX_VISITS} visits")

    def starts(self) -> list[datetime]:
        step = timedelta(weeks=self.every)
        return [self.first + number * step for number in range(self.count)]


def describe(first: datetime, every: int, count: int) -> str:
    """The line printed on the patient's card, such as "Mondays at 09:00, 6 visits"."""
    pace = "" if every == 1 else f" every {every} weeks"
    return f"{first:%A}s at {first:%H:%M}{pace}, {count} visits"
