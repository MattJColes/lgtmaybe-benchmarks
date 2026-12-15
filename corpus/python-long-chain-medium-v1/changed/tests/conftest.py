from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from clinic.api import ClinicApi
from clinic.diary import Diary
from clinic.people import Clinician, Directory, Patient, Role, User
from clinic.reminders import DeliveryFailed
from clinic.rooms import Room

RECEPTION = User("rob", Role.RECEPTION)


class FakeMessenger:
    def __init__(self) -> None:
        self.sent: dict[str, str] = {}
        self.failures = 0

    def send(self, phone: str, text: str, *, key: str) -> None:
        if self.failures:
            self.failures -= 1
            raise DeliveryFailed(phone)
        self.sent.setdefault(key, f"{phone}: {text}")


@dataclass
class Clinic:
    """The whole service, with a clock that tests can move."""

    now: datetime = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
    messenger: FakeMessenger = field(default_factory=FakeMessenger)

    def __post_init__(self) -> None:
        directory = Directory(
            [
                Patient("pat", "Pat", "0100"),
                Patient("quinn", "Quinn", "0101"),
                Patient("wes", "Wes", "0102", access=frozenset({"step-free"})),
            ],
            [Clinician("lee", "Dr Lee"), Clinician("kim", "Dr Kim")],
        )
        rooms = [
            Room("plain"),
            Room("ground", frozenset({"step-free", "couch", "sink"})),
        ]
        self.api = ClinicApi(directory, rooms, Diary(), self.messenger, lambda: self.now)

    def book(
        self,
        start: str,
        patient: str = "pat",
        clinician: str = "lee",
        kind: str = "checkup",
    ) -> dict[str, object]:
        return self.api.book(RECEPTION, patient, clinician, kind, start)

    def pass_time(self, **span: int) -> None:
        self.now += timedelta(**span)


@pytest.fixture
def clinic() -> Clinic:
    return Clinic()
