"""The kinds of visit patients can book and what each one needs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from clinic.people import Patient

SLOT = timedelta(minutes=10)


@dataclass(frozen=True, slots=True)
class AppointmentType:
    id: str
    name: str
    length: int
    notice_hours: int
    features: frozenset[str] = frozenset()

    @property
    def duration(self) -> timedelta:
        return self.length * SLOT


KINDS = {
    kind.id: kind
    for kind in (
        AppointmentType("phone", "Phone call", length=1, notice_hours=0),
        AppointmentType("checkup", "Check-up", length=3, notice_hours=2),
        AppointmentType("dressing", "Dressing change", 3, 2, frozenset({"sink"})),
        AppointmentType("physio", "Physiotherapy", 4, 24, frozenset({"couch"})),
    )
}


@dataclass(frozen=True, slots=True)
class VisitNeeds:
    """What has to be free for a visit to go ahead."""

    kind_id: str
    duration: timedelta
    features: frozenset[str]


def needs_of(kind: AppointmentType, patient: Patient) -> VisitNeeds:
    return VisitNeeds(kind.id, kind.duration, kind.features | patient.access)
