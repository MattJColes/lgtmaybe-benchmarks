"""Orders placed with suppliers."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date

from shop.links import LinkStore


class UnknownOrder(Exception):
    """No open order line has this number."""


@dataclass(frozen=True, slots=True)
class Arrival:
    """Goods on their way, and the product they restock."""

    sku: str
    quantity: int
    unit_cost: int
    due: date


class OrderBook:
    def __init__(self, db: sqlite3.Connection, links: LinkStore) -> None:
        self._db = db
        self._links = links

    def place(self, supplier_id: str, code: str, quantity: int, unit_cost: int, due: date) -> int:
        """Record an order line at the supplier's price, and return its number."""
        if quantity <= 0 or unit_cost <= 0:
            raise ValueError("an order needs a quantity and a cost above zero")
        if not self._links.is_linked(supplier_id, code):
            raise ValueError(f"link code {code!r} to a product before ordering it")
        row = self._db.execute(
            "INSERT INTO order_lines (supplier_id, code, quantity, unit_cost, due)"
            " VALUES (?, ?, ?, ?, ?) RETURNING id",
            (supplier_id, code, quantity, unit_cost, due.isoformat()),
        ).fetchone()
        return int(row["id"])

    def receive(self, line_id: int) -> None:
        """Close a line whose goods have come. The next stock count adds them to the shelves."""
        closed = self._db.execute(
            "UPDATE order_lines SET received = 1 WHERE id = ? AND received = 0", (line_id,)
        )
        if not closed.rowcount:
            raise UnknownOrder(line_id)

    def arrivals(self, supplier_id: str) -> list[Arrival]:
        """Open order lines with the products they restock, soonest first."""
        rows = self._db.execute(
            "SELECT sku, quantity, unit_cost, due FROM order_lines"
            " JOIN supplier_links USING (supplier_id, code)"
            " WHERE supplier_id = ? AND received = 0 ORDER BY due, order_lines.id, sku",
            (supplier_id,),
        )
        return [Arrival(**{**dict(row), "due": date.fromisoformat(row["due"])}) for row in rows]
