"""Estimates what an account will owe at the end of the month."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from billing.accounts import Account
from billing.periods import Period, days_in
from billing.plans import plan_for
from billing.rating import allowances, overage, price
from billing.rollups import UsageBook


@dataclass(frozen=True, slots=True)
class Forecast:
    units: dict[str, int]
    total_cents: int


def scale_to_month(units: int, elapsed: int, days: int) -> int:
    """Carry on at the average rate so far, rounded to the nearest unit."""
    return (units * days + elapsed // 2) // elapsed


def forecast_month(account: Account, period: Period, today: date, usage: UsageBook) -> Forecast:
    """Project the month from its usage so far.

    Today counts as a whole day, so there is always at least one day to average over.
    """
    elapsed = (today - period.start).days + 1
    days = days_in(period)
    units = {
        meter: scale_to_month(used, elapsed, days)
        for meter, used in usage.account_units(account.id, period).items()
    }
    plan = plan_for(account)
    extra = overage(units, allowances(plan, units))
    usage_cents = sum(price(plan, meter, count) for meter, count in extra.items())
    return Forecast(units, plan.monthly_cents + usage_cents)
