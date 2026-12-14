from dataclasses import dataclass, field

from billing.ports import PaymentGateway


@dataclass
class Invoice:
    customer_id: str
    lines: list[int] = field(default_factory=list)

    def total_cents(self) -> int:
        return sum(self.lines)

    def settle(self, gateway: PaymentGateway) -> str:
        return gateway.charge(self.customer_id, self.total_cents())
