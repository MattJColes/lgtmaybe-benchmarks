from typing import Protocol

from orders.model import Order


class OrderRepository(Protocol):
    def add(self, order: Order) -> None:
        """Store a new order; raise DuplicateOrder if its order_id is already stored."""
        ...

    def get(self, order_id: str) -> Order | None:
        """Return the stored order with `order_id`, or None."""
        ...
