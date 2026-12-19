"""Pricing policy in cents for catalogue editors."""


def floor_cents(*, clearance: bool = False) -> int:
    if clearance:
        return 25
    return 50


def review_threshold_cents() -> int:
    return 100
