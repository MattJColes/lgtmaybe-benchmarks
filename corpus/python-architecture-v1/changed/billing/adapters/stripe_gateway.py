import os
from dataclasses import dataclass


@dataclass(frozen=True)
class StripeGateway:
    api_key: str

    @classmethod
    def from_environment(cls) -> "StripeGateway":
        return cls(os.environ["STRIPE_API_KEY"])

    def charge(self, customer_id: str, amount_cents: int) -> str:
        return f"ch_{customer_id}_{amount_cents}"
