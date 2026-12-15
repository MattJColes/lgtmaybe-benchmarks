import sqlite3

from orders.model import Order


class SqliteOrderRepository:
    """Keeps orders in SQLite so local runs survive a restart."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self._connection.execute(
            "CREATE TABLE IF NOT EXISTS orders ("
            "order_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL, status TEXT NOT NULL)"
        )

    def add(self, order: Order) -> None:
        # Used as a context manager, the connection commits on success and rolls back on error.
        with self._connection:
            self._connection.execute(
                "INSERT INTO orders (order_id, customer_id, status) VALUES (?, ?, ?)",
                (order.order_id, order.customer_id, order.status),
            )

    def get(self, order_id: str) -> Order | None:
        row = self._connection.execute(
            "SELECT order_id, customer_id, status FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        return None if row is None else Order(row[0], row[1], row[2])
