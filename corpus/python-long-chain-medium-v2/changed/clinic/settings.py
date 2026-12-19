"""Clinic-wide settings, which a patient or clinician can narrow."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class ClinicSettings:
    zone: ZoneInfo = ZoneInfo("Europe/London")
    opens: time = time(8, 0)
    closes: time = time(18, 0)
    gap_minutes: int = 10
    reminder_hours: int = 24
    offer_hours: int = 4


def most_specific(*values: int | None) -> int:
    """Choose between settings listed from the narrowest to the widest."""
    return next(filter(None, values), 0)
