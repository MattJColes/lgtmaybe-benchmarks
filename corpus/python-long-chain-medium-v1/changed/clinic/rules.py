"""When visits may take place."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from clinic.catalogue import AppointmentType
from clinic.clock import ClinicClock
from clinic.people import Clinician
from clinic.settings import ClinicSettings, most_specific


class Unavailable(Exception):
    """The visit cannot take place at that time."""


def opening_hours(
    day: date, clock: ClinicClock, settings: ClinicSettings
) -> tuple[datetime, datetime]:
    return clock.at(day, settings.opens), clock.at(day, settings.closes)


def gap_between(clinician: Clinician, settings: ClinicSettings) -> timedelta:
    """Time kept clear on both sides of each of the clinician's visits."""
    return timedelta(minutes=most_specific(clinician.gap_minutes, settings.gap_minutes))


def earliest_start(kind: AppointmentType, now: datetime) -> datetime:
    return now + timedelta(hours=kind.notice_hours)


def check_notice(kind: AppointmentType, start: datetime, now: datetime) -> None:
    """Refuse a request that comes too late, or is for a time that has passed."""
    if start < earliest_start(kind, now):
        raise Unavailable(f"{kind.name} needs {kind.notice_hours} hours' notice")
