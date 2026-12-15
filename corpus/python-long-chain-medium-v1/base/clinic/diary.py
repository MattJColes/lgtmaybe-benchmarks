"""Booked visits and the diary that keeps them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Status(Enum):
    BOOKED = "booked"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class Visit:
    id: str
    patient_id: str
    clinician_id: str
    kind_id: str
    start: datetime
    end: datetime
    status: Status = Status.BOOKED

    def overlaps(self, start: datetime, end: datetime) -> bool:
        return self.start < end and start < self.end


class Diary:
    """Every visit the clinic has ever booked.

    One process owns the diary and handles one request at a time.
    """

    def __init__(self) -> None:
        self._visits: dict[str, Visit] = {}

    def get(self, visit_id: str) -> Visit:
        return self._visits[visit_id]

    def save(self, visits: Iterable[Visit]) -> None:
        """Add visits, or replace those with the same id."""
        for visit in visits:
            self._visits[visit.id] = visit

    def between(self, start: datetime, end: datetime) -> list[Visit]:
        """Visits that start in the range, in order, with cancelled ones."""
        found = [visit for visit in self._visits.values() if start <= visit.start < end]
        return sorted(found, key=lambda visit: (visit.start, visit.id))

    def clashes(self, clinician_id: str, start: datetime, end: datetime) -> bool:
        return any(
            visit.clinician_id == clinician_id
            and visit.status is Status.BOOKED
            and visit.overlaps(start, end)
            for visit in self._visits.values()
        )
