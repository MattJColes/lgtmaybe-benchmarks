import pytest

from clinic.people import Role, User

RECEPTION = User("rob", Role.RECEPTION)


def test_a_patient_is_reminded_once_a_day_ahead(clinic) -> None:
    visit = clinic.book("2026-01-07T09:00")
    assert clinic.api.send_reminders() == 0
    clinic.pass_time(days=1, hours=1)
    assert clinic.api.send_reminders() == 1
    assert clinic.api.send_reminders() == 0
    assert clinic.messenger.sent == {
        visit["id"]: "0100: Hello Pat, you are due to see Dr Lee on Wednesday 07 January at 09:00."
    }


def test_a_patient_can_ask_for_an_earlier_reminder(clinic) -> None:
    clinic.api.set_reminder(RECEPTION, "pat", 72)
    clinic.book("2026-01-07T09:00")
    assert clinic.api.send_reminders() == 1
    with pytest.raises(ValueError, match="1 to 168"):
        clinic.api.set_reminder(RECEPTION, "pat", 0)


def test_a_failed_reminder_is_sent_by_the_next_run(clinic) -> None:
    clinic.book("2026-01-05T15:00")
    clinic.book("2026-01-05T16:00", "quinn")
    clinic.messenger.failures = 1
    assert clinic.api.send_reminders() == 1
    assert clinic.api.send_reminders() == 1
    assert len(clinic.messenger.sent) == 2


def test_a_cancelled_visit_is_not_announced(clinic) -> None:
    visit = clinic.book("2026-01-05T15:00")
    clinic.api.cancel(RECEPTION, visit["id"])
    assert clinic.api.send_reminders() == 0
