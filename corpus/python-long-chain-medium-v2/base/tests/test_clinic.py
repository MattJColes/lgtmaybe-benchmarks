from datetime import UTC, date, datetime

import pytest

from clinic.api import ClinicApi
from clinic.desk import Unavailable
from clinic.diary import Diary
from clinic.people import Clinician, Directory, Patient, User

NOW = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
USER = User("rob")


@pytest.fixture
def api() -> ClinicApi:
    directory = Directory([Patient("pat", "Pat", "0100")], [Clinician("lee", "Dr Lee")])
    return ClinicApi(directory, Diary(), lambda: NOW)


def test_a_booked_visit_appears_on_its_day(api: ClinicApi) -> None:
    visit = api.book(USER, "pat", "lee", "checkup", "2026-01-12T09:00")
    assert visit["start"] == "2026-01-12T09:00:00+00:00"
    assert api.day_list(USER, date(2026, 1, 12)) == [visit]
    assert api.day_list(USER, date(2026, 1, 13)) == []


def test_a_clinician_gets_a_gap_between_visits(api: ClinicApi) -> None:
    api.book(USER, "pat", "lee", "checkup", "2026-01-12T09:00")
    with pytest.raises(Unavailable):
        api.book(USER, "pat", "lee", "phone", "2026-01-12T09:30")
    api.book(USER, "pat", "lee", "phone", "2026-01-12T09:40")


def test_a_visit_must_fit_in_opening_hours(api: ClinicApi) -> None:
    with pytest.raises(Unavailable):
        api.book(USER, "pat", "lee", "checkup", "2026-01-12T17:40")


def test_a_visit_needs_notice(api: ClinicApi) -> None:
    with pytest.raises(Unavailable, match="24 hours"):
        api.book(USER, "pat", "lee", "physio", "2026-01-05T12:00")


def test_a_cancelled_visit_frees_its_time(api: ClinicApi) -> None:
    visit = api.book(USER, "pat", "lee", "checkup", "2026-01-12T09:00")
    assert api.cancel(USER, str(visit["id"]))["status"] == "cancelled"
    api.book(USER, "pat", "lee", "checkup", "2026-01-12T09:00")
    with pytest.raises(ValueError, match="upcoming"):
        api.cancel(USER, str(visit["id"]))
