"""The kinds of visit patients can book."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True, slots=True)
class AppointmentType:
    id: str
    name: str
    minutes: int
    notice_hours: int

    @property
    def duration(self) -> timedelta:
        return timedelta(minutes=self.minutes)


KINDS = {
    kind.id: kind
    for kind in (
        AppointmentType("phone", "Phone call", minutes=10, notice_hours=0),
        AppointmentType("checkup", "Check-up", minutes=30, notice_hours=2),
        AppointmentType("dressing", "Dressing change", minutes=30, notice_hours=2),
        AppointmentType("physio", "Physiotherapy", minutes=40, notice_hours=24),
    )
}
