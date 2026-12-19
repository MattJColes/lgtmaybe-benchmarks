"""Account statements: every invoice, oldest first, as plain text."""

from __future__ import annotations

from billing.accounts import Account
from billing.invoices import Invoice, InvoiceStore


def entry_heading(invoice: Invoice, store: InvoiceStore) -> str:
    """Heads an invoice's entry, such as "7. 2026-07"."""
    return f"{store.position(invoice)}. {invoice.month}"


def render_statement(account: Account, store: InvoiceStore) -> str:
    out = [f"Statement for {account.name}"]
    for invoice in sorted(store.for_account(account.id), key=lambda item: item.month):
        out.append("")
        out.append(entry_heading(invoice, store))
        for line in invoice.lines:
            out.append(f"  {line.description:<32}{line.cents / 100:>12,.2f}")
        out.append(f"  {'Total':<32}{invoice.total_cents / 100:>12,.2f}")
    return "\n".join(out) + "\n"
