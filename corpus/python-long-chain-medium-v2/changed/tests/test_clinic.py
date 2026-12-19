from datetime import date, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from clinic.clock import ClinicClock
from clinic.people import NotAllowed, Role, User
from clinic.rules import Unavailable

RECEPTION = User("rob", Role.RECEPTION)
CLINICIAN = User("lee", Role.CLINICIAN)
MANAGER = User("mo", Role.MANAGER)
DAY = date(2026, 1, 12)


def test_a_booked_visit_appears_on_its_day(clinic) -> None:
    visit = clinic.book("2026-01-12T09:00")
    assert visit["start"] == "2026-01-12T09:00:00+00:00"
    assert clinic.api.day_list(RECEPTION, DAY) == [visit]
    assert clinic.api.day_list(RECEPTION, date(2026, 1, 13)) == []


def test_a_clinician_gets_a_gap_between_visits(clinic) -> None:
    clinic.book("2026-01-12T09:00")
    with pytest.raises(Unavailable):
        clinic.book("2026-01-12T09:30", kind="phone")
    clinic.book("2026-01-12T09:40", kind="phone")


def test_a_manager_can_lengthen_a_clinicians_gap(clinic) -> None:
    clinic.api.set_gap(MANAGER, "lee", 20)
    clinic.book("2026-01-12T09:00")
    with pytest.raises(Unavailable):
        clinic.book("2026-01-12T09:40")
    clinic.book("2026-01-12T09:50")
    with pytest.raises(ValueError, match="0 to 60"):
        clinic.api.set_gap(MANAGER, "lee", 61)
    with pytest.raises(NotAllowed):
        clinic.api.set_gap(RECEPTION, "lee", 5)


def test_a_visit_must_fit_in_opening_hours(clinic) -> None:
    clinic.book("2026-01-12T17:30")
    with pytest.raises(Unavailable):
        clinic.book("2026-01-13T17:40")


def test_a_visit_needs_notice(clinic) -> None:
    with pytest.raises(Unavailable, match="24 hours"):
        clinic.book("2026-01-05T12:00", kind="physio")
    clinic.book("2026-01-05T08:00", kind="phone")


def test_a_cancelled_visit_frees_its_time(clinic) -> None:
    visit = clinic.book("2026-01-12T09:00")
    answer = clinic.api.cancel(RECEPTION, visit["id"])
    assert answer["visit"]["status"] == "cancelled"
    assert answer["offer"] is None
    clinic.book("2026-01-12T09:00")
    with pytest.raises(ValueError, match="upcoming"):
        clinic.api.cancel(RECEPTION, visit["id"])


def test_visits_at_the_same_time_need_rooms_of_their_own(clinic) -> None:
    assert clinic.book("2026-01-12T09:00")["room"] == "plain"
    assert clinic.book("2026-01-12T09:00", "quinn", "kim")["room"] == "ground"
    clinic.book("2026-01-13T09:00", "wes")
    with pytest.raises(Unavailable):
        clinic.book("2026-01-13T09:00", "quinn", "kim", "dressing")


def test_open_times_leave_out_visits_gaps_and_short_notice(clinic) -> None:
    clinic.book("2026-01-05T11:00")
    times = clinic.api.open_times(RECEPTION, "quinn", "lee", "checkup", date(2026, 1, 5))
    assert times[:4] == ["10:00", "10:10", "10:20", "11:40"]
    assert times[-1] == "17:30"


def test_open_times_follow_changes_to_the_diary(clinic) -> None:
    def times() -> list[str]:
        return clinic.api.open_times(RECEPTION, "pat", "lee", "checkup", DAY)

    assert times()[0] == "08:00"
    visit = clinic.book("2026-01-12T08:00")
    assert times()[0] == "08:40"
    clinic.api.cancel(RECEPTION, visit["id"])
    assert times()[0] == "08:00"


def test_notes_are_for_clinicians(clinic) -> None:
    visit = clinic.book("2026-01-12T09:00")
    written = clinic.api.write_note(CLINICIAN, visit["id"], "Needs a blood test")
    assert written["note"] == "Needs a blood test"
    assert clinic.api.patient_history(CLINICIAN, "pat") == [written]
    assert clinic.api.day_list(CLINICIAN, DAY) == [written]
    assert "note" not in clinic.api.day_list(RECEPTION, DAY)[0]
    with pytest.raises(NotAllowed):
        clinic.api.patient_history(RECEPTION, "pat")
    with pytest.raises(NotAllowed):
        clinic.api.write_note(RECEPTION, visit["id"], "Hello")
    with pytest.raises(ValueError, match="2000"):
        clinic.api.write_note(CLINICIAN, visit["id"], "x" * 2_001)


def test_recent_changes_come_newest_first(clinic) -> None:
    visit = clinic.book("2026-01-12T09:00")
    clinic.pass_time(minutes=5)
    clinic.api.cancel(RECEPTION, visit["id"])
    changes = clinic.api.recent_changes(RECEPTION)
    assert [(item["at"][11:16], item["by"], item["action"]) for item in changes] == [
        ("08:05", "rob", "cancelled"),
        ("08:00", "rob", "booked"),
    ]


def test_the_clock_handles_the_days_when_clocks_change() -> None:
    clock = ClinicClock(ZoneInfo("Europe/London"))
    start, end = clock.span(date(2026, 3, 29), date(2026, 3, 29))
    assert end - start == timedelta(hours=23)
    assert clock.at(date(2026, 3, 30), time(9)).hour == 8
    with pytest.raises(ValueError, match="skip"):
        clock.read("2026-03-29T01:30")
    with pytest.raises(ValueError, match="offset"):
        clock.read("2026-03-30T09:00+01:00")
    assert clock.read("2026-10-25T01:30").hour == 0
