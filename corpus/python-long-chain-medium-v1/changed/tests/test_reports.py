from datetime import date

import pytest

from clinic.people import NotAllowed, Role, User

RECEPTION = User("rob", Role.RECEPTION)
MANAGER = User("mo", Role.MANAGER)


def hold_visits(clinic) -> None:
    """Two weeks with two visits each, where one patient misses the first."""
    for start, clinician, arrived in (
        ("2026-01-06T09:00", "lee", False),
        ("2026-01-07T09:00", "kim", True),
        ("2026-01-13T09:00", "lee", True),
        ("2026-01-14T09:00", "kim", True),
    ):
        visit = clinic.book(start, clinician=clinician)
        with pytest.raises(ValueError, match="started"):
            clinic.api.record_arrival(RECEPTION, visit["id"], arrived)
        while f"{clinic.now:%Y-%m-%dT%H:%M}" < start:
            clinic.pass_time(hours=1)
        clinic.api.record_arrival(RECEPTION, visit["id"], arrived)


def test_the_report_sums_up_attendance(clinic) -> None:
    hold_visits(clinic)
    report = clinic.api.attendance_report(MANAGER, date(2026, 1, 7), 2)
    assert report["visits"] == 4
    assert report["visits_per_week"] == 2.0
    assert report["no_show_percent"] == 25.0
    assert report["clinicians"] == {"kim": 0.0, "lee": 50.0}


def test_a_quiet_week_counts_as_no_visits_but_has_no_rate(clinic) -> None:
    hold_visits(clinic)
    visits, no_shows = clinic.api.attendance_report(MANAGER, date(2026, 1, 12), 2)["charts"]
    assert [point["value"] for point in visits["points"]] == [2, 0]
    assert no_shows["points"] == [{"week": "2026-01-12", "value": 0.0}]


def test_the_report_is_for_managers_and_has_a_limit(clinic) -> None:
    with pytest.raises(NotAllowed):
        clinic.api.attendance_report(RECEPTION, date(2026, 1, 5), 1)
    with pytest.raises(ValueError, match="1 to 53"):
        clinic.api.attendance_report(MANAGER, date(2026, 1, 5), 54)
