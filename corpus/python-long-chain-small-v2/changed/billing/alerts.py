"""Warns an account before it uses up an allowance."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Protocol

from billing.accounts import Account, require_member
from billing.periods import Period
from billing.plans import plan_for
from billing.rollups import UsageBook

DEFAULT_PERCENT = 80


class DeliveryFailed(Exception):
    """The mail service did not confirm the message."""


class Mailer(Protocol):
    def send(self, to: str, text: str, *, key: str) -> None:
        """Send once per key: a repeated key is accepted and ignored."""


@dataclass(frozen=True, slots=True)
class Alert:
    account_id: str
    month: str
    meter: str
    percent: int


class AlertSettings:
    """The percentage of an allowance at which each account is warned."""

    def __init__(self) -> None:
        self._percent: dict[str, int] = {}

    def get(self, account_id: str) -> int:
        return self._percent.get(account_id, DEFAULT_PERCENT)

    def change(self, account: Account, user: str, percent: int) -> None:
        require_member(account, user)
        if not 1 <= percent <= 100:
            raise ValueError("percent must be between 1 and 100")
        self._percent[account.id] = percent


def due_alerts(
    account: Account, period: Period, usage: UsageBook, settings: AlertSettings
) -> list[Alert]:
    """One alert for each limited meter at or past the account's warning level."""
    plan = plan_for(account)
    used: Counter[str] = Counter()
    for row in usage.rows(account.id, period):
        used[row.meter] += row.units
    alerts = []
    for meter, units in sorted(used.items()):
        limit = plan.allowance(meter)
        if limit is None:
            continue
        percent = units * 100 // limit
        if percent >= settings.get(account.id):
            alerts.append(Alert(account.id, period.key, meter, percent))
    return alerts


def send_alert(alert: Alert, account: Account, mailer: Mailer, *, attempts: int = 3) -> bool:
    """Tell every member, at most once a month for each meter. False if any was not reached."""
    text = f"{account.name} has used {alert.percent}% of its {alert.meter} for {alert.month}."
    topic = f"{alert.account_id}/{alert.month}/{alert.meter}"
    reached = [
        _deliver(mailer, member, text, f"{topic}/{member}", attempts)
        for member in sorted(account.members)
    ]
    return all(reached)


def _deliver(mailer: Mailer, member: str, text: str, key: str, attempts: int) -> bool:
    for _ in range(attempts):
        try:
            mailer.send(member, text, key=key)
        except DeliveryFailed:
            continue
        return True
    return False
