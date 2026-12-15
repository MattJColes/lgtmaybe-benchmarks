import pytest

from clinic.people import Role, User
from clinic.waitlist import OfferClosed

RECEPTION = User("rob", Role.RECEPTION)


def join(clinic, patient: str, clinician: str = "lee", kind: str = "checkup") -> str:
    return clinic.api.join_waitlist(RECEPTION, patient, clinician, kind)["id"]


def cancel_a_visit(clinic) -> dict[str, object] | None:
    visit = clinic.book("2026-01-12T09:00")
    return clinic.api.cancel(RECEPTION, visit["id"])["offer"]


def test_freed_time_goes_to_whoever_has_waited_longest(clinic) -> None:
    first = join(clinic, "quinn")
    join(clinic, "pat")
    offer = cancel_a_visit(clinic)
    assert offer["entry"] == first
    assert offer["start"] == "2026-01-12T09:00:00+00:00"
    assert offer["expires"] == "2026-01-05T12:00:00+00:00"


def test_an_accepted_offer_becomes_a_visit(clinic) -> None:
    join(clinic, "quinn")
    offer = cancel_a_visit(clinic)
    visit = clinic.api.accept_offer(RECEPTION, offer["id"])
    assert (visit["patient"], visit["start"]) == ("quinn", offer["start"])
    assert clinic.api.waitlist(RECEPTION) == {"entries": [], "offers": []}
    with pytest.raises(OfferClosed):
        clinic.api.accept_offer(RECEPTION, offer["id"])


def test_a_declined_offer_moves_on_and_keeps_the_place(clinic) -> None:
    first, second = join(clinic, "quinn"), join(clinic, "pat")
    offer = cancel_a_visit(clinic)
    following = clinic.api.decline_offer(RECEPTION, offer["id"])
    assert following["entry"] == second
    assert clinic.api.decline_offer(RECEPTION, following["id"]) is None
    entries = clinic.api.waitlist(RECEPTION)["entries"]
    assert [entry["id"] for entry in entries] == [first, second]


def test_an_offer_runs_out(clinic) -> None:
    join(clinic, "quinn")
    offer = cancel_a_visit(clinic)
    clinic.pass_time(hours=4)
    with pytest.raises(OfferClosed):
        clinic.api.accept_offer(RECEPTION, offer["id"])
    assert clinic.api.waitlist(RECEPTION)["offers"] == []
    assert cancel_a_visit(clinic)["entry"] == offer["entry"]


def test_offers_respect_the_clinician_and_the_room(clinic) -> None:
    join(clinic, "quinn", "kim")
    join(clinic, "wes")
    assert cancel_a_visit(clinic) is None


def test_joining_twice_keeps_one_place(clinic) -> None:
    assert join(clinic, "quinn") == join(clinic, "quinn")
    assert len(clinic.api.waitlist(RECEPTION)["entries"]) == 1


def test_leaving_withdraws_the_offer(clinic) -> None:
    entry = join(clinic, "quinn")
    offer = cancel_a_visit(clinic)
    clinic.api.leave_waitlist(RECEPTION, entry)
    with pytest.raises(OfferClosed):
        clinic.api.accept_offer(RECEPTION, offer["id"])
