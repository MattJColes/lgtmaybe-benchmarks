from dataclasses import replace

from orders.model import Order
from orders.ports import OrderRepository


def place_order(repository: OrderRepository, order_id: str, customer_id: str) -> Order:
    order = Order(order_id, customer_id, "pending")
    repository.save(order)
    return order


def confirm_order(repository: OrderRepository, order_id: str) -> Order:
    order = repository.get(order_id)
    if order is None:
        raise LookupError(order_id)
    confirmed = replace(order, status="confirmed")
    repository.save(confirmed)
    return confirmed
