"""Units on the shop's own shelves."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable

from shop.page_cache import PageCache
from shop.products import Product


class StockRoom:
    def __init__(self, db: sqlite3.Connection, cache: PageCache) -> None:
        self._db = db
        self._cache = cache

    def set_level(self, product: Product, quantity: int, revision: int) -> None:
        if quantity < 0:
            raise ValueError("stock cannot be negative")
        self._db.execute(
            "INSERT INTO stock (sku, quantity) VALUES (?, ?)"
            " ON CONFLICT (sku) DO UPDATE SET quantity = excluded.quantity",
            (product.sku, quantity),
        )
        self._db.execute(
            "INSERT INTO stock_changes (revision, sku, quantity) VALUES (?, ?, ?)",
            (revision, product.sku, quantity),
        )
        self._cache.drop(f"product/{product.sku}", f"category/{product.category}")

    def levels(self, skus: Iterable[str]) -> dict[str, int]:
        """Units by SKU. Products never counted are left out."""
        rows = self._db.execute(
            "SELECT sku, quantity FROM stock WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return {row["sku"]: row["quantity"] for row in rows}
