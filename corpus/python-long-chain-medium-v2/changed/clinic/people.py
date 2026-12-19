"""Patients and the staff who look after them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from enum import Enum

MAX_REMINDER_HOURS = 168


class NotAllowed(Exception):
    """The user's role does not cover this action."""


class Role(Enum):
    RECEPTION = "reception"
    CLINICIAN = "clinician"
    MANAGER = "manager"


@dataclass(frozen=True, slots=True)
class User:
    """A signed-in member of staff."""

    id: str
    role: Role


@dataclass(frozen=True, slots=True)
class Patient:
    """Someone the clinic treats.

    Access lists the room features this patient always needs, such as "step-free".
    """

    id: str
    name: str
    phone: str
    access: frozenset[str] = frozenset()
    reminder_hours: int | None = None


@dataclass(frozen=True, slots=True)
class Clinician:
    id: str
    name: str
    gap_minutes: int | None = None


class Directory:
    """Everyone the clinic knows, by id."""

    def __init__(self, patients: Iterable[Patient], clinicians: Iterable[Clinician]) -> None:
        self._patients = {patient.id: patient for patient in patients}
        self._clinicians = {clinician.id: clinician for clinician in clinicians}

    def patient(self, patient_id: str) -> Patient:
        return self._patients[patient_id]

    def clinician(self, clinician_id: str) -> Clinician:
        return self._clinicians[clinician_id]

    def set_gap(self, clinician_id: str, minutes: int) -> None:
        """Record how long this clinician likes between visits."""
        if not 0 <= minutes <= 60:
            raise ValueError("a gap must be from 0 to 60 minutes")
        clinician = self._clinicians[clinician_id]
        self._clinicians[clinician_id] = replace(clinician, gap_minutes=minutes)

    def set_reminder(self, patient_id: str, hours: int) -> None:
        """Record how far ahead of a visit this patient likes to be reminded."""
        if not 1 <= hours <= MAX_REMINDER_HOURS:
            raise ValueError(f"a reminder must be from 1 to {MAX_REMINDER_HOURS} hours ahead")
        patient = self._patients[patient_id]
        self._patients[patient_id] = replace(patient, reminder_hours=hours)


def require_role(user: User, *roles: Role) -> None:
    if user.role not in roles:
        raise NotAllowed(f"{user.id} may not do this")
