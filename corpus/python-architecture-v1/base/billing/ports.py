from typing import Protocol


class PaymentGateway(Protocol):
    def charge(self, customer_id: str, amount_cents: int) -> str: ...
