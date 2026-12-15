"""Books repeating visits together."""

from __future__ import annotations

import uuid
from dataclasses import replace

from clinic.catalogue import AppointmentType
from clinic.clock import ClinicClock
from clinic.desk import Desk
from clinic.diary import Diary, Visit
from clinic.people import Clinician, Patient
from clinic.recurrence import Weekly
from clinic.rules import Unavailable


class SeriesDesk:
    def __init__(self, desk: Desk, diary: Diary, clock: ClinicClock) -> None:
        self._desk = desk
        self._diary = diary
        self._clock = clock

    def book(
        self, clinician: Clinician, patient: Patient, kind: AppointmentType, pattern: Weekly
    ) -> list[Visit]:
        """Book the whole series, or nothing if any of its visits does not fit."""
        series_id = uuid.uuid4().hex
        visits: list[Visit] = []
        blocked: list[str] = []
        for start in pattern.starts():
            visit = self._desk.draft(clinician, patient, kind, start)
            if visit is None:
                blocked.append(f"{self._clock.local(start):%d %B}")
            else:
                visits.append(replace(visit, series_id=series_id))
        if blocked:
            raise Unavailable(f"{clinician.name} cannot do {', '.join(blocked)}")
        self._diary.save(visits)
        return visits
