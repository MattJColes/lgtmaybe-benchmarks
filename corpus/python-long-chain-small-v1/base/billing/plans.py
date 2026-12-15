"""The plans customers can subscribe to."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Plan:
    id: str
    name: str
    monthly_cents: int


PLANS = {
    "starter": Plan("starter", "Starter", 1_900),
    "team": Plan("team", "Team", 9_900),
    "scale": Plan("scale", "Scale", 49_900),
}


def find_plan(plan_id: str) -> Plan:
    return PLANS[plan_id]
