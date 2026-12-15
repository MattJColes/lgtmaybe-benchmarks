import sqlite3

from orders.adapters.memory import InMemoryOrderRepository
from orders.adapters.sqlite import SqliteOrderRepository
from orders.ports import OrderRepository


def repository(connection: sqlite3.Connection | None = None) -> OrderRepository:
    """Use SQLite when the caller passes a connection it owns, memory otherwise."""
    if connection is None:
        return InMemoryOrderRepository()
    return SqliteOrderRepository(connection)
