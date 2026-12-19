"""Selling prices."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable

from shop.page_cache import PageCache
from shop.price_log import PriceLog
from shop.products import Product


class PriceList:
    def __init__(self, db: sqlite3.Connection, log: PriceLog, cache: PageCache) -> None:
        self._db = db
        self._log = log
        self._cache = cache

    def set(self, product: Product, pence: int, revision: int) -> None:
        if pence <= 0:
            raise ValueError("a price must be above zero")
        self._db.execute(
            "INSERT INTO prices (sku, pence) VALUES (?, ?)"
            " ON CONFLICT (sku) DO UPDATE SET pence = excluded.pence",
            (product.sku, pence),
        )
        self._log.record({product.sku: pence}, revision)
        self._cache.drop(f"product/{product.sku}", f"category/{product.category}")

    def current(self, skus: Iterable[str]) -> dict[str, int]:
        """Prices by SKU. Products without a price are left out."""
        rows = self._db.execute(
            "SELECT sku, pence FROM prices WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return {row["sku"]: row["pence"] for row in rows}
