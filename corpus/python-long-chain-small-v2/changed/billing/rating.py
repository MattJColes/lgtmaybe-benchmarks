"""Prices metered usage."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from billing.plans import Plan


def allowances(plan: Plan, meters: Iterable[str]) -> dict[str, int]:
    """The plan's monthly allowance for each meter that has one."""
    limits = {meter: plan.allowance(meter) for meter in meters}
    return {meter: limit for meter, limit in limits.items() if limit is not None}


def overage(used: Mapping[str, int], included: Mapping[str, int]) -> dict[str, int]:
    """Units to charge for: whatever was used beyond the included units."""
    extra = {meter: units - included.get(meter, 0) for meter, units in used.items()}
    return {meter: units for meter, units in extra.items() if units > 0}


def price(plan: Plan, meter: str, units: int) -> int:
    """The cost of a meter's chargeable units, in cents."""
    return units * plan.unit_cents[meter]


class PriceBook:
    """Remembers prices so closing a month does not work out the same one repeatedly."""

    def __init__(self) -> None:
        self._prices: dict[tuple[str, int, str, int], int] = {}

    def price(self, plan: Plan, meter: str, units: int) -> int:
        key = (plan.id, plan.revision, meter, units)
        if key not in self._prices:
            self._prices[key] = price(plan, meter, units)
        return self._prices[key]
