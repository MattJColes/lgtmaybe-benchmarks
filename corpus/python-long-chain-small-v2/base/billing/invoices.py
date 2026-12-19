"""Monthly invoices for flat-rate plans."""

from __future__ import annotations

from dataclasses import dataclass

from billing.accounts import Account
from billing.plans import find_plan


@dataclass(frozen=True, slots=True)
class Invoice:
    account_id: str
    month: str
    description: str
    total_cents: int


class InvoiceStore:
    def __init__(self) -> None:
        self._invoices: dict[tuple[str, str], Invoice] = {}

    def add(self, invoice: Invoice) -> None:
        """Save an invoice, replacing the one from an earlier close of the same month."""
        self._invoices[invoice.account_id, invoice.month] = invoice

    def for_account(self, account_id: str) -> list[Invoice]:
        return [item for item in self._invoices.values() if item.account_id == account_id]


def create_invoice(account: Account, month: str, store: InvoiceStore) -> Invoice:
    plan = find_plan(account.plan_id)
    invoice = Invoice(
        account_id=account.id,
        month=month,
        description=f"{plan.name} plan",
        total_cents=plan.monthly_cents,
    )
    store.add(invoice)
    return invoice
