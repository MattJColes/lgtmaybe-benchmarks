"""Request handlers for the front desk."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from clinic import clock
from clinic.catalogue import KINDS
from clinic.desk import Desk
from clinic.diary import Diary, Visit
from clinic.people import Directory, User


class ClinicApi:
    """Every caller is a signed-in member of staff.

    The web layer answers "not found" to a KeyError and shows the text of a ValueError or
    Unavailable to the user.
    """

    def __init__(self, directory: Directory, diary: Diary, now: Callable[[], datetime]) -> None:
        self._directory = directory
        self._diary = diary
        self._now = now
        self._desk = Desk(diary)

    def book(
        self, user: User, patient_id: str, clinician_id: str, kind_id: str, start: str
    ) -> dict[str, object]:
        visit = self._desk.book(
            self._directory.clinician(clinician_id),
            self._directory.patient(patient_id),
            KINDS[kind_id],
            clock.read(start),
            self._now(),
        )
        return _visit_data(visit)

    def cancel(self, user: User, visit_id: str) -> dict[str, object]:
        return _visit_data(self._desk.cancel(visit_id, self._now()))

    def day_list(self, user: User, day: date) -> list[dict[str, object]]:
        start = clock.at(day, time.min)
        end = clock.at(day + timedelta(days=1), time.min)
        return [_visit_data(visit) for visit in self._diary.between(start, end)]


def _visit_data(visit: Visit) -> dict[str, object]:
    return {
        "id": visit.id,
        "patient": visit.patient_id,
        "clinician": visit.clinician_id,
        "kind": visit.kind_id,
        "start": clock.local(visit.start).isoformat(),
        "status": visit.status.value,
    }
