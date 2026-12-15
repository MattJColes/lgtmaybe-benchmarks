from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    customer_id: str
    status: str


class DuplicateOrder(Exception):
    """An order with this id is already stored."""
