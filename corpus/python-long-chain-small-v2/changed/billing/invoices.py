"""Monthly invoices: the plan's flat fee plus metered usage."""

from __future__ import annotations

from dataclasses import dataclass

from billing.accounts import Account
from billing.periods import Period
from billing.plans import plan_for
from billing.rating import PriceBook, allowances, overage
from billing.rollups import UsageBook


@dataclass(frozen=True, slots=True)
class InvoiceLine:
    description: str
    cents: int


@dataclass(frozen=True, slots=True)
class Invoice:
    account_id: str
    month: str
    lines: tuple[InvoiceLine, ...]

    @property
    def total_cents(self) -> int:
        return sum(line.cents for line in self.lines)


class InvoiceStore:
    def __init__(self) -> None:
        self._invoices: dict[tuple[str, str], Invoice] = {}

    def add(self, invoice: Invoice) -> None:
        """Save an invoice, replacing the one from an earlier close of the same month."""
        self._invoices[invoice.account_id, invoice.month] = invoice

    def for_account(self, account_id: str) -> list[Invoice]:
        return [item for item in self._invoices.values() if item.account_id == account_id]

    def position(self, invoice: Invoice) -> int:
        """Where the invoice comes in its account's history, starting at 1."""
        history = sorted(self.for_account(invoice.account_id), key=lambda item: item.month)
        return history.index(invoice) + 1


class Invoicer:
    """Creates each account's invoice from its saved usage."""

    def __init__(self, usage: UsageBook, store: InvoiceStore) -> None:
        self._usage = usage
        self._store = store
        self._prices = PriceBook()

    def usage_lines(self, account: Account, period: Period) -> list[InvoiceLine]:
        plan = plan_for(account)
        used = self._usage.account_units(account.id, period)
        extra = overage(used, allowances(plan, used))
        return [
            InvoiceLine(f"{units} extra {meter}", self._prices.price(plan, meter, units))
            for meter, units in sorted(extra.items())
        ]

    def create(self, account: Account, period: Period) -> Invoice:
        plan = plan_for(account)
        flat_fee = InvoiceLine(f"{plan.name} plan", plan.monthly_cents)
        lines = (flat_fee, *self.usage_lines(account, period))
        invoice = Invoice(account.id, period.key, lines)
        self._store.add(invoice)
        return invoice
