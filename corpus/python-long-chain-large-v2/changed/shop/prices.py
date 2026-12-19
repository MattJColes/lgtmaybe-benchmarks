"""Selling prices."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping

from shop.page_cache import PageCache
from shop.price_log import PriceLog
from shop.products import Product


class PriceList:
    def __init__(self, db: sqlite3.Connection, log: PriceLog, cache: PageCache) -> None:
        self._db = db
        self._log = log
        self._cache = cache

    def set(self, product: Product, pence: int, revision: int) -> None:
        self._save({product.sku: pence})
        self._log.record({product.sku: pence}, revision)
        self._cache.drop([product.sku, product.category])

    def set_many(self, prices: Mapping[str, int], revision: int) -> None:
        """Change the price of any number of products as one revision."""
        if not prices:
            return
        self._save(prices)
        self._log.record(prices, revision)
        self._cache.clear()

    def _save(self, prices: Mapping[str, int]) -> None:
        if any(pence <= 0 for pence in prices.values()):
            raise ValueError("a price must be above zero")
        self._db.executemany(
            "INSERT INTO prices (sku, pence) VALUES (?, ?)"
            " ON CONFLICT (sku) DO UPDATE SET pence = excluded.pence",
            list(prices.items()),
        )

    def current(self, skus: Iterable[str]) -> dict[str, int]:
        """Prices by SKU. Products without a price are left out."""
        rows = self._db.execute(
            "SELECT sku, pence FROM prices WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return {row["sku"]: row["pence"] for row in rows}
