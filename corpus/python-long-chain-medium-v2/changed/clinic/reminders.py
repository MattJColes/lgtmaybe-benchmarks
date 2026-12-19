"""Texts patients ahead of their visits."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Protocol

from clinic.clock import ClinicClock
from clinic.diary import Diary, Status, Visit
from clinic.people import MAX_REMINDER_HOURS, Directory, Patient
from clinic.settings import ClinicSettings, most_specific


class DeliveryFailed(Exception):
    """The text service did not confirm the message."""


class Messenger(Protocol):
    def send(self, phone: str, text: str, *, key: str) -> None:
        """Send once per key: a repeated key is accepted and ignored."""


def lead_time(patient: Patient, settings: ClinicSettings) -> timedelta:
    """How far ahead to remind the patient: their own choice, or else the clinic's."""
    return timedelta(hours=most_specific(patient.reminder_hours, settings.reminder_hours))


class Reminders:
    def __init__(
        self,
        diary: Diary,
        directory: Directory,
        messenger: Messenger,
        clock: ClinicClock,
        settings: ClinicSettings,
    ) -> None:
        self._diary = diary
        self._directory = directory
        self._messenger = messenger
        self._clock = clock
        self._settings = settings
        self._sent: set[str] = set()

    def send_due(self, now: datetime) -> int:
        """Remind everyone whose time has come and return how many were reached.

        A text that fails is left for the next run.
        """
        furthest = max(MAX_REMINDER_HOURS, self._settings.reminder_hours)
        upcoming = self._diary.between(now, now + timedelta(hours=furthest, minutes=1))
        self._sent &= {visit.id for visit in upcoming}
        reached = 0
        for visit in upcoming:
            if visit.status is not Status.BOOKED or visit.id in self._sent:
                continue
            patient = self._directory.patient(visit.patient_id)
            if visit.start - lead_time(patient, self._settings) > now:
                continue
            try:
                self._messenger.send(patient.phone, self._text(patient, visit), key=visit.id)
            except DeliveryFailed:
                continue
            self._sent.add(visit.id)
            reached += 1
        return reached

    def _text(self, patient: Patient, visit: Visit) -> str:
        clinician = self._directory.clinician(visit.clinician_id)
        when = f"{self._clock.local(visit.start):%A %d %B at %H:%M}"
        return f"Hello {patient.name}, you are due to see {clinician.name} on {when}."
