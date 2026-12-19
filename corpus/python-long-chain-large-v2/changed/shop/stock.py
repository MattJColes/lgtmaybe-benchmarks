"""Units on the shop's own shelves."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping

from shop.changes import Change
from shop.page_cache import PageCache
from shop.products import Product


class StockRoom:
    def __init__(self, db: sqlite3.Connection, cache: PageCache) -> None:
        self._db = db
        self._cache = cache

    def set_level(self, product: Product, quantity: int, revision: int) -> None:
        self.save({product.sku: quantity}, revision)
        self._cache.drop([product.sku, product.category])

    def save(self, levels: Mapping[str, int], revision: int) -> None:
        """Store levels and log the change, without touching the page cache."""
        if any(quantity < 0 for quantity in levels.values()):
            raise ValueError("stock cannot be negative")
        self._db.executemany(
            "INSERT INTO stock (sku, quantity) VALUES (?, ?)"
            " ON CONFLICT (sku) DO UPDATE SET quantity = excluded.quantity",
            list(levels.items()),
        )
        self._db.executemany(
            "INSERT INTO stock_changes (revision, sku, quantity) VALUES (?, ?, ?)",
            [(revision, sku, quantity) for sku, quantity in levels.items()],
        )

    def levels(self, skus: Iterable[str]) -> dict[str, int]:
        """Units by SKU. Products never counted are left out."""
        rows = self._db.execute(
            "SELECT sku, quantity FROM stock WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return {row["sku"]: row["quantity"] for row in rows}

    def changes_after(self, position: int, limit: int) -> list[Change]:
        """The next levels to pass on, oldest first."""
        rows = self._db.execute(
            "SELECT id AS position, sku, quantity AS value FROM stock_changes"
            " WHERE id > ? ORDER BY id LIMIT ?",
            (position, limit),
        )
        return [Change(**row) for row in rows]
