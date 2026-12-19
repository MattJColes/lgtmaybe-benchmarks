"""Offers freed time to the waitlist."""

from __future__ import annotations

from datetime import datetime, timedelta

from clinic.catalogue import KINDS
from clinic.clock import ClinicClock
from clinic.desk import Desk
from clinic.diary import Diary, Visit
from clinic.openings import opening_at
from clinic.people import Directory
from clinic.rooms import Room
from clinic.settings import ClinicSettings
from clinic.waitlist import Offer, Waitlist


class OfferDesk:
    """Reception phones the patient about each offer and enters the answer.

    An offer without an answer lapses: its time is open to ordinary booking, and the patient
    keeps their place. Patients on the waitlist have asked to be called at short notice, so the
    usual notice does not apply to them.
    """

    def __init__(
        self,
        waitlist: Waitlist,
        desk: Desk,
        directory: Directory,
        diary: Diary,
        clock: ClinicClock,
        settings: ClinicSettings,
    ) -> None:
        self._waitlist = waitlist
        self._desk = desk
        self._directory = directory
        self._diary = diary
        self._clock = clock
        self._settings = settings

    def offer_time(
        self, clinician_id: str, start: datetime, room: Room, now: datetime
    ) -> Offer | None:
        """Offer a time to the next patient it suits, if it is still free and to come."""
        if start <= now:
            return None
        clinician = self._directory.clinician(clinician_id)
        opening = opening_at(clinician, start, room, self._diary, self._clock, self._settings)
        if opening is None:
            return None
        entry = self._waitlist.next_for(opening, now)
        if entry is None:
            return None
        expires = min(start, now + timedelta(hours=self._settings.offer_hours))
        return self._waitlist.offer(entry, opening, expires, now)

    def accept(self, offer_id: str, now: datetime) -> Visit:
        """Book the offered time. Two answers to one offer lead to one visit."""
        entry, opening = self._waitlist.claim(offer_id, now)
        return self._desk.book(
            self._directory.clinician(entry.clinician_id),
            self._directory.patient(entry.patient_id),
            KINDS[entry.kind_id],
            opening.start,
        )

    def decline(self, offer_id: str, now: datetime) -> Offer | None:
        """Close the offer and make the next one for the same time, if anyone else wants it."""
        opening = self._waitlist.turn_down(offer_id, now)
        return self.offer_time(opening.clinician_id, opening.start, opening.room, now)
