from datetime import date

import pytest

from clinic.people import Role, User
from clinic.rules import Unavailable

RECEPTION = User("rob", Role.RECEPTION)


def book_series(clinic, *, every: int = 2, count: int = 3) -> dict[str, object]:
    return clinic.api.book_series(
        RECEPTION, "pat", "lee", "checkup", "2026-01-12T09:00", every=every, count=count
    )


def test_a_series_repeats_at_its_interval(clinic) -> None:
    booked = book_series(clinic)
    assert booked["card"] == "Mondays at 09:00 every 2 weeks, 3 visits"
    assert [visit["start"][:16] for visit in booked["visits"]] == [
        "2026-01-12T09:00",
        "2026-01-26T09:00",
        "2026-02-09T09:00",
    ]
    assert len({visit["series"] for visit in booked["visits"]}) == 1


def test_a_series_is_booked_whole_or_not_at_all(clinic) -> None:
    clinic.book("2026-01-26T09:20", "quinn")
    with pytest.raises(Unavailable, match="26 January"):
        book_series(clinic)
    assert clinic.api.day_list(RECEPTION, date(2026, 1, 12)) == []


@pytest.mark.parametrize(("every", "count"), [(0, 3), (13, 3), (1, 1), (1, 53)])
def test_a_series_has_limits(clinic, every: int, count: int) -> None:
    with pytest.raises(ValueError, match="must"):
        book_series(clinic, every=every, count=count)


def test_one_visit_of_a_series_can_be_cancelled(clinic) -> None:
    visits = book_series(clinic)["visits"]
    clinic.api.cancel(RECEPTION, visits[1]["id"])
    left = [clinic.api.day_list(RECEPTION, date.fromisoformat(v["start"][:10])) for v in visits]
    assert [day[0]["status"] for day in left] == ["booked", "cancelled", "booked"]
