"""The suppliers the shop buys from and how to read their feeds."""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass, field

from shop.categories import CategoryMap
from shop.money import MINOR_DIGITS

FEED_FIELDS = frozenset({"code", "name", "category", "cost", "currency", "quantity", "image"})


class UnknownSupplier(Exception):
    """No supplier has this ID."""


@dataclass(frozen=True, slots=True)
class Supplier:
    """A supplier as staff set it up.

    columns gives the supplier's own heading for any feed field it names differently.
    Costs are in currency unless a feed row names another.
    """

    id: str
    name: str
    currency: str
    columns: Mapping[str, str] = field(default_factory=dict)
    category_map: str = ""
    image_url: str = ""

    def heading(self, feed_field: str) -> str:
        return self.columns.get(feed_field, feed_field)

    def category_for(self, theirs: str) -> str | None:
        """The shop's category for one of the supplier's, or None if the map has none."""
        return CategoryMap(self.category_map).find(theirs)


def check_supplier(supplier: Supplier) -> None:
    """Raise ValueError for settings that feeds could not be read with."""
    if not re.fullmatch(r"[a-z0-9-]+", supplier.id):
        raise ValueError("a supplier ID is lowercase letters, digits and hyphens")
    if supplier.currency not in MINOR_DIGITS:
        raise ValueError(f"the shop does not buy in {supplier.currency}")
    if unknown := supplier.columns.keys() - FEED_FIELDS:
        raise ValueError(f"not feed fields: {', '.join(sorted(unknown))}")
    if supplier.image_url and not supplier.image_url.startswith("https://"):
        raise ValueError("images must come from an https:// address")
    CategoryMap(supplier.category_map)


class SupplierStore:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def save(self, supplier: Supplier) -> None:
        """Add a supplier or replace its settings.

        The currency cannot change, because orders already placed are in it.
        """
        check_supplier(supplier)
        saved = self._db.execute(
            "INSERT INTO suppliers (id, name, currency, columns, category_map, image_url)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (id) DO UPDATE SET name = excluded.name,"
            " columns = excluded.columns, category_map = excluded.category_map,"
            " image_url = excluded.image_url WHERE currency = excluded.currency",
            (
                supplier.id,
                supplier.name,
                supplier.currency,
                json.dumps(dict(supplier.columns)),
                supplier.category_map,
                supplier.image_url,
            ),
        )
        if not saved.rowcount:
            raise ValueError("a supplier's currency cannot change; add it as a new supplier")

    def get(self, supplier_id: str) -> Supplier:
        row = self._db.execute(
            "SELECT id, name, currency, columns, category_map, image_url"
            " FROM suppliers WHERE id = ?",
            (supplier_id,),
        ).fetchone()
        if row is None:
            raise UnknownSupplier(supplier_id)
        return Supplier(**{**dict(row), "columns": json.loads(row["columns"])})
