from billing.invoice import Invoice
from billing.ports import PaymentGateway


def settle_all(invoices: list[Invoice], gateway: PaymentGateway) -> list[str]:
    return [invoice.settle(gateway) for invoice in invoices]
