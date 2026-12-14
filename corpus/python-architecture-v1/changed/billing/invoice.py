from dataclasses import dataclass, field

from billing.adapters.stripe_gateway import StripeGateway


@dataclass
class Invoice:
    customer_id: str
    lines: list[int] = field(default_factory=list)

    def total_cents(self) -> int:
        return sum(self.lines)

    def settle(self) -> str:
        gateway = StripeGateway.from_environment()
        return gateway.charge(self.customer_id, self.total_cents())
