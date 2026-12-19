"""Invoice terms in calendar days."""


def payment_days(*, enterprise: bool = False) -> int:
    if enterprise:
        return 60
    return 14


def dispute_window_days() -> int:
    return 30
