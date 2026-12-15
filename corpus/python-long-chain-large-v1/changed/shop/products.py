"""Products and the categories they are listed in."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass


class UnknownProduct(Exception):
    """No product has this SKU."""


@dataclass(frozen=True, slots=True)
class Product:
    sku: str
    name: str
    category: str
    description: str = ""


class ProductStore:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def add(self, product: Product) -> None:
        added = self._db.execute(
            "INSERT INTO products (sku, name, category, description) VALUES (?, ?, ?, ?)"
            " ON CONFLICT (sku) DO NOTHING",
            (product.sku, product.name, product.category, product.description),
        )
        if not added.rowcount:
            raise ValueError(f"SKU {product.sku} is already in use")

    def get(self, sku: str) -> Product:
        row = self._db.execute(
            "SELECT sku, name, category, description FROM products WHERE sku = ?", (sku,)
        ).fetchone()
        if row is None:
            raise UnknownProduct(sku)
        return Product(**row)

    def known(self, skus: Iterable[str]) -> set[str]:
        """Those of the SKUs that belong to a product."""
        rows = self._db.execute(
            "SELECT sku FROM products WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return {row["sku"] for row in rows}

    def in_category(self, category: str) -> list[Product]:
        rows = self._db.execute(
            "SELECT sku, name, category, description FROM products"
            " WHERE category = ? ORDER BY name, sku",
            (category,),
        )
        return [Product(**row) for row in rows]
