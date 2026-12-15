"""Patients and the staff who look after them."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class User:
    """A signed-in member of staff."""

    id: str


@dataclass(frozen=True, slots=True)
class Patient:
    id: str
    name: str
    phone: str


@dataclass(frozen=True, slots=True)
class Clinician:
    id: str
    name: str


class Directory:
    """Everyone the clinic knows, by id."""

    def __init__(self, patients: Iterable[Patient], clinicians: Iterable[Clinician]) -> None:
        self._patients = {patient.id: patient for patient in patients}
        self._clinicians = {clinician.id: clinician for clinician in clinicians}

    def patient(self, patient_id: str) -> Patient:
        return self._patients[patient_id]

    def clinician(self, clinician_id: str) -> Clinician:
        return self._clinicians[clinician_id]
