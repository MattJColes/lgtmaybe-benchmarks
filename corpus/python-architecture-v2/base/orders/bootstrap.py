from orders.adapters.memory import InMemoryOrderRepository
from orders.ports import OrderRepository


def repository() -> OrderRepository:
    return InMemoryOrderRepository()
