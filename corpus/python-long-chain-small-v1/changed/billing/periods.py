"""Billing periods."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Period:
    start: date
    end: date

    @property
    def key(self) -> str:
        return f"{self.start:%Y-%m}"


def month_period(month: str) -> Period:
    """The period for a "YYYY-MM" month."""
    year, number = (int(part) for part in month.split("-"))
    final_day = calendar.monthrange(year, number)[1]
    return Period(date(year, number, 1), date(year, number, final_day))


def days_in(period: Period) -> int:
    return (period.end - period.start).days + 1
