"""Patients waiting for an earlier visit, and the times they have been offered."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from datetime import datetime

from clinic.catalogue import AppointmentType, needs_of
from clinic.openings import Opening
from clinic.people import Clinician, Patient


class OfferClosed(Exception):
    """The offer has been answered or has run out."""


@dataclass(frozen=True, slots=True)
class Entry:
    """One patient's place in the queue. Passed holds the times they have turned down."""

    id: str
    patient_id: str
    clinician_id: str
    kind_id: str
    size: int
    features: frozenset[str]
    passed: frozenset[datetime] = frozenset()


@dataclass(frozen=True, slots=True)
class Offer:
    id: str
    entry_id: str
    opening: Opening
    expires: datetime


class Waitlist:
    """The queue, in the order patients joined it."""

    def __init__(self) -> None:
        self._entries: dict[str, Entry] = {}
        self._offers: dict[str, Offer] = {}

    def entries(self) -> list[Entry]:
        return list(self._entries.values())

    def join(self, patient: Patient, clinician: Clinician, kind: AppointmentType) -> Entry:
        """Add the patient to the end of the queue, or return the place they already have."""
        wanted = (patient.id, clinician.id, kind.id)
        for entry in self._entries.values():
            if (entry.patient_id, entry.clinician_id, entry.kind_id) == wanted:
                return entry
        features = needs_of(kind, patient).features
        entry = Entry(uuid.uuid4().hex, *wanted, size=kind.length, features=features)
        self._entries[entry.id] = entry
        return entry

    def leave(self, entry_id: str) -> None:
        """Take a patient out of the queue, along with any offer they have."""
        del self._entries[entry_id]
        self._offers = {
            offer.id: offer for offer in self._offers.values() if offer.entry_id != entry_id
        }

    def open_offers(self, now: datetime) -> list[Offer]:
        return [offer for offer in self._offers.values() if offer.expires > now]

    def next_for(self, opening: Opening, now: datetime) -> Entry | None:
        """The first patient in the queue to suit the opening and not be considering another."""
        considering = {offer.entry_id for offer in self.open_offers(now)}
        for entry in self._entries.values():
            if (
                entry.id not in considering
                and entry.clinician_id == opening.clinician_id
                and entry.size <= opening.size
                and entry.features <= opening.room.features
                and opening.start not in entry.passed
            ):
                return entry
        return None

    def offer(self, entry: Entry, opening: Opening, expires: datetime, now: datetime) -> Offer:
        """Record an offer, and forget those that have run out."""
        offer = Offer(uuid.uuid4().hex, entry.id, opening, expires)
        self._offers = {item.id: item for item in (*self.open_offers(now), offer)}
        return offer

    def claim(self, offer_id: str, now: datetime) -> tuple[Entry, Opening]:
        offer = self._open_offer(offer_id, now)
        del self._offers[offer_id]
        return self._entries.pop(offer.entry_id), offer.opening

    def turn_down(self, offer_id: str, now: datetime) -> Opening:
        """Close an offer. The patient keeps their place for other times."""
        offer = self._open_offer(offer_id, now)
        del self._offers[offer_id]
        entry = self._entries[offer.entry_id]
        passed = entry.passed | {offer.opening.start}
        self._entries[entry.id] = replace(entry, passed=passed)
        return offer.opening

    def _open_offer(self, offer_id: str, now: datetime) -> Offer:
        offer = self._offers.get(offer_id)
        if offer is None or offer.expires <= now:
            raise OfferClosed(offer_id)
        return offer
