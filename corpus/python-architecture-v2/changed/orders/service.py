import sqlite3

from orders.model import DuplicateOrder, Order
from orders.ports import OrderRepository


def place_order(repository: OrderRepository, order_id: str, customer_id: str) -> Order:
    order = Order(order_id, customer_id, "pending")
    try:
        repository.add(order)
    except sqlite3.IntegrityError as error:
        raise DuplicateOrder(order_id) from error
    return order
