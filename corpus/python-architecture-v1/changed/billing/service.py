from billing.invoice import Invoice


def settle_all(invoices: list[Invoice]) -> list[str]:
    return [invoice.settle() for invoice in invoices]
