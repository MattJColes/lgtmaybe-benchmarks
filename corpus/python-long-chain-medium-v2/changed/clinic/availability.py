"""Works out the times a clinician could see a patient."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from datetime import date, datetime

from clinic.catalogue import SLOT, VisitNeeds
from clinic.clock import ClinicClock
from clinic.diary import Diary
from clinic.people import Clinician
from clinic.rooms import Room, place_visit
from clinic.rules import gap_between, opening_hours
from clinic.settings import ClinicSettings

MAX_REMEMBERED = 500


class Availability:
    """Start times by day, remembered because the booking page asks again on every click."""

    def __init__(
        self,
        diary: Diary,
        rooms: Sequence[Room],
        clock: ClinicClock,
        settings: ClinicSettings,
    ) -> None:
        self._diary = diary
        self._rooms = rooms
        self._clock = clock
        self._settings = settings
        self._revision = diary.revision
        self._found: dict[tuple[Clinician, str, date], list[datetime]] = {}

    def starts(self, clinician: Clinician, needs: VisitNeeds, day: date) -> list[datetime]:
        """Times on the day when the visit could start, whether or not they have passed."""
        if self._revision != self._diary.revision or len(self._found) >= MAX_REMEMBERED:
            self._found.clear()
            self._revision = self._diary.revision
        key = (clinician, needs.kind_id, day)
        if key not in self._found:
            self._found[key] = list(self._search(clinician, needs, day))
        return list(self._found[key])

    def _search(self, clinician: Clinician, needs: VisitNeeds, day: date) -> Iterator[datetime]:
        gap = gap_between(clinician, self._settings)
        start, closes = opening_hours(day, self._clock, self._settings)
        visits = self._diary.overlapping(start - gap, closes + gap)
        while start + needs.duration <= closes:
            if place_visit(self._rooms, clinician.id, needs, start, gap, visits):
                yield start
            start += SLOT
