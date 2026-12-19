"""Turns records into data for the pages."""

from __future__ import annotations

from clinic.clock import ClinicClock
from clinic.diary import Visit
from clinic.people import Role, User
from clinic.waitlist import Entry, Offer


def visit_data(visit: Visit, clock: ClinicClock) -> dict[str, object]:
    return {
        "id": visit.id,
        "patient": visit.patient_id,
        "clinician": visit.clinician_id,
        "kind": visit.kind_id,
        "room": visit.room_id,
        "start": clock.local(visit.start).isoformat(),
        "status": visit.status.value,
        "series": visit.series_id,
        "note": visit.note,
    }


def visible_to(user: User, data: dict[str, object]) -> dict[str, object]:
    """Leave out what a clinician wrote unless another clinician is reading."""
    if user.role is Role.CLINICIAN:
        return data
    return {name: value for name, value in data.items() if name != "note"}


def entry_data(entry: Entry) -> dict[str, object]:
    return {
        "id": entry.id,
        "patient": entry.patient_id,
        "clinician": entry.clinician_id,
        "kind": entry.kind_id,
    }


def offer_data(offer: Offer, clock: ClinicClock) -> dict[str, object]:
    return {
        "id": offer.id,
        "entry": offer.entry_id,
        "clinician": offer.opening.clinician_id,
        "start": clock.local(offer.opening.start).isoformat(),
        "expires": clock.local(offer.expires).isoformat(),
    }
