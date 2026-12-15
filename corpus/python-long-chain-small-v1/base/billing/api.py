"""Request handlers for the billing pages."""

from __future__ import annotations

from billing.accounts import AccountStore, require_member
from billing.invoices import InvoiceStore, create_invoice


class BillingApi:
    def __init__(self, accounts: AccountStore, invoices: InvoiceStore) -> None:
        self._accounts = accounts
        self._invoices = invoices

    def list_invoices(self, user: str, account_id: str) -> list[dict[str, object]]:
        account = self._accounts.get(account_id)
        require_member(account, user)
        return [
            {
                "month": invoice.month,
                "description": invoice.description,
                "total_cents": invoice.total_cents,
            }
            for invoice in self._invoices.for_account(account_id)
        ]

    def close_month(self, month: str) -> int:
        """Invoice every account; the scheduler calls this on the first of the month."""
        accounts = self._accounts.all()
        for account in accounts:
            create_invoice(account, month, self._invoices)
        return len(accounts)
