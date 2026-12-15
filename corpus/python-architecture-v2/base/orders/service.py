from orders.model import Order
from orders.ports import OrderRepository


def place_order(repository: OrderRepository, order_id: str, customer_id: str) -> Order:
    order = Order(order_id, customer_id, "pending")
    repository.add(order)
    return order
