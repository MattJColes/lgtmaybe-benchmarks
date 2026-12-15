from typing import Protocol

from orders.model import Order


class OrderRepository(Protocol):
    def save(self, order: Order) -> None:
        """Store `order`, replacing any stored order with the same order_id."""
        ...

    def get(self, order_id: str) -> Order | None:
        """Return the stored order with `order_id`, or None."""
        ...
