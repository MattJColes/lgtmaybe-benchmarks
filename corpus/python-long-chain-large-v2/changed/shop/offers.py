"""What each supplier charges and can send, by product."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass

from shop.feeds.rows import FeedRow


@dataclass(frozen=True, slots=True)
class Offer:
    supplier_id: str
    code: str
    sku: str
    cost: int
    currency: str
    quantity: int


class OfferStore:
    """Each supplier's latest terms. An offer stands until a later feed row replaces it."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def save(self, supplier_id: str, rows: Iterable[FeedRow]) -> dict[str, list[str]]:
        """Save the terms in a supplier's rows, and return the products they apply to by code."""
        latest = {row.code: row for row in rows}
        # CROSS JOIN makes SQLite look up links by row, not scan the rows for every link.
        saved = self._db.execute(
            "INSERT INTO offers (supplier_id, code, sku, cost, currency, quantity, image)"
            " SELECT supplier_id, code, sku, value ->> 'cost', value ->> 'currency',"
            " value ->> 'quantity', value ->> 'image'"
            " FROM json_each(?) CROSS JOIN supplier_links ON code = value ->> 'code'"
            " WHERE supplier_id = ?"
            " ON CONFLICT (supplier_id, code, sku) DO UPDATE SET cost = excluded.cost,"
            " currency = excluded.currency, quantity = excluded.quantity,"
            " image = excluded.image RETURNING code, sku",
            (json.dumps([asdict(row) for row in latest.values()]), supplier_id),
        )
        skus: dict[str, list[str]] = {code: [] for code in latest}
        for record in saved.fetchall():
            skus[record["code"]].append(record["sku"])
        return skus

    def share(self, supplier_id: str, code: str, sku: str) -> bool:
        """Give a product the terms its code already has for another, if there are any."""
        shared = self._db.execute(
            "INSERT INTO offers (supplier_id, code, sku, cost, currency, quantity, image)"
            " SELECT supplier_id, code, ?, cost, currency, quantity, image FROM offers"
            " WHERE supplier_id = ? AND code = ? LIMIT 1"
            " ON CONFLICT (supplier_id, code, sku) DO NOTHING",
            (sku, supplier_id, code),
        )
        return shared.rowcount > 0

    def for_products(self, skus: Iterable[str]) -> dict[str, list[Offer]]:
        rows = self._db.execute(
            "SELECT supplier_id, code, sku, cost, currency, quantity FROM offers"
            " WHERE sku IN (SELECT value FROM json_each(?)) ORDER BY supplier_id, code",
            (json.dumps(list(skus)),),
        )
        offers = defaultdict(list)
        for row in rows:
            offers[row["sku"]].append(Offer(**row))
        return dict(offers)

    def from_supplier(self, supplier_id: str) -> list[Offer]:
        rows = self._db.execute(
            "SELECT supplier_id, code, sku, cost, currency, quantity FROM offers"
            " WHERE supplier_id = ? ORDER BY code, sku",
            (supplier_id,),
        )
        return [Offer(**row) for row in rows]

    def quantities(self, skus: Iterable[str]) -> list[tuple[str, int]]:
        """What each supplier of the products last said it can send, with the SKU."""
        rows = self._db.execute(
            "SELECT sku, quantity FROM offers WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return [(row["sku"], row["quantity"]) for row in rows]
