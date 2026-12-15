"""Measures the free time from the start of a cancelled visit."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from clinic.clock import ClinicClock
from clinic.diary import Diary
from clinic.people import Clinician
from clinic.rooms import Room
from clinic.rules import gap_between, opening_hours
from clinic.settings import ClinicSettings


@dataclass(frozen=True, slots=True)
class Opening:
    """Free time shared by a clinician and the room that goes with it."""

    clinician_id: str
    start: datetime
    size: int
    room: Room


def opening_at(
    clinician: Clinician,
    start: datetime,
    room: Room,
    diary: Diary,
    clock: ClinicClock,
    settings: ClinicSettings,
) -> Opening | None:
    """The time from start until the clinician or the room is next busy, or the clinic closes."""
    gap = gap_between(clinician, settings)
    _, closes = opening_hours(clock.day(start), clock, settings)
    limits = [closes]
    for visit in diary.overlapping(start - gap, closes):
        if visit.clinician_id == clinician.id:
            limits.append(visit.start - gap)
        elif visit.room_id == room.id and visit.end > start:
            limits.append(visit.start)
    size = (min(limits) - start) // timedelta(minutes=1)
    return Opening(clinician.id, start, size, room) if size > 0 else None
