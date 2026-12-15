"""Books visits and follows them to their end."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime

from clinic.catalogue import AppointmentType, needs_of
from clinic.clock import ClinicClock
from clinic.diary import Diary, Status, Visit
from clinic.people import Clinician, Patient
from clinic.rooms import Room, place_visit
from clinic.rules import Unavailable, gap_between, opening_hours
from clinic.settings import ClinicSettings


class Desk:
    """Keeps clinicians and rooms from being booked twice.

    One patient may have visits that overlap, because a joint appointment is booked once for
    each clinician who takes part.
    """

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

    def draft(
        self, clinician: Clinician, patient: Patient, kind: AppointmentType, start: datetime
    ) -> Visit | None:
        """Make out a visit without saving it, or None if it cannot be held then."""
        needs = needs_of(kind, patient)
        end = start + needs.duration
        opens, closes = opening_hours(self._clock.day(start), self._clock, self._settings)
        if start < opens or end > closes:
            return None
        gap = gap_between(clinician, self._settings)
        visits = self._diary.overlapping(start - gap, end + gap)
        room = place_visit(self._rooms, clinician.id, needs, start, gap, visits)
        if room is None:
            return None
        return Visit(uuid.uuid4().hex, patient.id, clinician.id, kind.id, room.id, start, end)

    def book(
        self, clinician: Clinician, patient: Patient, kind: AppointmentType, start: datetime
    ) -> Visit:
        visit = self.draft(clinician, patient, kind, start)
        if visit is None:
            when = f"{self._clock.local(start):%d %B at %H:%M}"
            raise Unavailable(f"{clinician.name} cannot see {patient.name} on {when}")
        self._diary.save([visit])
        return visit

    def cancel(self, visit_id: str, now: datetime) -> Visit:
        visit = self._diary.get(visit_id)
        if visit.status is not Status.BOOKED or visit.start <= now:
            raise ValueError("only an upcoming visit can be cancelled")
        return self._finish(visit, Status.CANCELLED)

    def record_arrival(self, visit_id: str, arrived: bool, now: datetime) -> Visit:
        """Close a visit once its start has passed."""
        visit = self._diary.get(visit_id)
        if visit.status is not Status.BOOKED or visit.start > now:
            raise ValueError("only a booked visit that has started can be closed")
        return self._finish(visit, Status.ATTENDED if arrived else Status.MISSED)

    def _finish(self, visit: Visit, status: Status) -> Visit:
        finished = replace(visit, status=status)
        self._diary.save([finished])
        return finished
