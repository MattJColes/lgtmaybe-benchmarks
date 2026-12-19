"""Converts between the clinic's wall clock and stored times."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class ClinicClock:
    zone: ZoneInfo

    def at(self, day: date, wall: time) -> datetime:
        return datetime.combine(day, wall, tzinfo=self.zone).astimezone(UTC)

    def read(self, text: str) -> datetime:
        """Read a date and time typed by staff, such as "2026-01-12T09:00".

        A time that happens twice when the clocks go back means the first. One that is
        skipped when they go forward is refused.
        """
        typed = datetime.fromisoformat(text)
        if typed.tzinfo is not None:
            raise ValueError("enter the clinic's own time, without an offset")
        moment = typed.replace(tzinfo=self.zone).astimezone(UTC)
        if self.local(moment).replace(tzinfo=None) != typed:
            raise ValueError(f"the clocks skip {text}")
        return moment

    def local(self, moment: datetime) -> datetime:
        return moment.astimezone(self.zone)

    def day(self, moment: datetime) -> date:
        return self.local(moment).date()

    def span(self, first: date, last: date) -> tuple[datetime, datetime]:
        """From the start of the first day to the end of the last."""
        return self.at(first, time.min), self.at(last + timedelta(days=1), time.min)
