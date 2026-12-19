"""Booking limits for the patient portal."""


def booking_horizon(previous_visits: int) -> int:
    """Days ahead a patient can book. Visit counts come from the diary."""
    return 90
