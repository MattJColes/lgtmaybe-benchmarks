"""Booked visits and the diary that keeps them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Status(Enum):
    BOOKED = "booked"
    ATTENDED = "attended"
    MISSED = "missed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class Visit:
    id: str
    patient_id: str
    clinician_id: str
    kind_id: str
    room_id: str
    start: datetime
    end: datetime
    status: Status = Status.BOOKED
    series_id: str | None = None
    note: str = ""

    def overlaps(self, start: datetime, end: datetime) -> bool:
        return self.start < end and start < self.end


class Diary:
    """Every visit the clinic has ever booked.

    One process owns the diary and handles one request at a time. The revision goes up
    with every change, so that answers worked out from the diary can be reused until then.
    """

    def __init__(self) -> None:
        self._visits: dict[str, Visit] = {}
        self.revision = 0

    def get(self, visit_id: str) -> Visit:
        return self._visits[visit_id]

    def save(self, visits: Iterable[Visit]) -> None:
        """Add visits, or replace those with the same id."""
        for visit in visits:
            self._visits[visit.id] = visit
        self.revision += 1

    def between(self, start: datetime, end: datetime) -> list[Visit]:
        """Visits that start in the range, in order, with cancelled ones."""
        found = [visit for visit in self._visits.values() if start <= visit.start < end]
        return sorted(found, key=lambda visit: (visit.start, visit.id))

    def for_patient(self, patient_id: str) -> list[Visit]:
        """The patient's visits, in order, with cancelled ones."""
        found = [visit for visit in self._visits.values() if visit.patient_id == patient_id]
        return sorted(found, key=lambda visit: (visit.start, visit.id))

    def overlapping(self, start: datetime, end: datetime) -> list[Visit]:
        """Visits that keep a clinician and a room busy for any of this time."""
        return [
            visit
            for visit in self._visits.values()
            if visit.status is not Status.CANCELLED and visit.overlaps(start, end)
        ]
