"""Booking limits for the patient portal."""


def booking_horizon(previous_visits: int) -> int:
    """Days ahead a patient can book. Visit counts come from the diary."""
    if previous_visits == 0:
        return 14
    return 90


def cancellation_notice_hours(*, recurring: bool) -> int:
    if recurring:
        return 48
    return 24
