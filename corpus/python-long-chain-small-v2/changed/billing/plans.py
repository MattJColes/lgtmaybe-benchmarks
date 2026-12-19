"""The plans customers can subscribe to, with their metered rates."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace

from billing.accounts import Account

# What one more unit costs once the allowance is used up, in cents. API calls are sold
# by the thousand, egress by the GB and storage by the GiB-day.
STANDARD_CENTS = {"api_calls": 40, "egress": 9, "storage": 2}


@dataclass(frozen=True, slots=True)
class Plan:
    """A plan as sold. Raise revision whenever its published rates change."""

    id: str
    name: str
    monthly_cents: int
    revision: int
    included: Mapping[str, int | None]
    unit_cents: Mapping[str, int]

    def allowance(self, meter: str) -> int | None:
        """Units included each month, or None when the plan does not limit the meter."""
        return self.included[meter]


PLANS = {
    "starter": Plan(
        id="starter",
        name="Starter",
        monthly_cents=1_900,
        revision=1,
        included={"api_calls": 100, "egress": 10, "storage": 150},
        unit_cents=STANDARD_CENTS,
    ),
    "team": Plan(
        id="team",
        name="Team",
        monthly_cents=9_900,
        revision=1,
        included={"api_calls": 1_000, "egress": 100, "storage": 3_000},
        unit_cents=STANDARD_CENTS,
    ),
    "scale": Plan(
        id="scale",
        name="Scale",
        monthly_cents=49_900,
        revision=1,
        included={"api_calls": None, "egress": 2_000, "storage": 60_000},
        unit_cents=STANDARD_CENTS,
    ),
}


def plan_for(account: Account) -> Plan:
    """The account's plan, with any rates its contract negotiated."""
    plan = PLANS[account.plan_id]
    if not account.negotiated_cents:
        return plan
    return replace(plan, unit_cents={**plan.unit_cents, **account.negotiated_cents})
