"""Books and cancels visits."""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import datetime, time, timedelta

from clinic import clock
from clinic.catalogue import AppointmentType
from clinic.diary import Diary, Status, Visit
from clinic.people import Clinician, Patient

OPENS = time(8, 0)
CLOSES = time(18, 0)
GAP = timedelta(minutes=10)


class Unavailable(Exception):
    """The visit cannot take place at that time."""


class Desk:
    def __init__(self, diary: Diary) -> None:
        self._diary = diary

    def book(
        self,
        clinician: Clinician,
        patient: Patient,
        kind: AppointmentType,
        start: datetime,
        now: datetime,
    ) -> Visit:
        if start < now + timedelta(hours=kind.notice_hours):
            raise Unavailable(f"{kind.name} needs {kind.notice_hours} hours' notice")
        end = start + kind.duration
        day = clock.local(start).date()
        if start < clock.at(day, OPENS) or end > clock.at(day, CLOSES):
            raise Unavailable("the clinic is closed at that time")
        if self._diary.clashes(clinician.id, start - GAP, end + GAP):
            raise Unavailable(f"{clinician.name} is busy at that time")
        visit = Visit(uuid.uuid4().hex, patient.id, clinician.id, kind.id, start, end)
        self._diary.save([visit])
        return visit

    def cancel(self, visit_id: str, now: datetime) -> Visit:
        visit = self._diary.get(visit_id)
        if visit.status is not Status.BOOKED or visit.start <= now:
            raise ValueError("only an upcoming visit can be cancelled")
        cancelled = replace(visit, status=Status.CANCELLED)
        self._diary.save([cancelled])
        return cancelled
