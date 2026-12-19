"""Every price the shop has set, in order."""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping

from shop.changes import Change


class PriceLog:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def record(self, prices: Mapping[str, int], revision: int) -> None:
        self._db.executemany(
            "INSERT INTO price_changes (revision, sku, pence) VALUES (?, ?, ?)",
            [(revision, sku, pence) for sku, pence in prices.items()],
        )

    def after(self, position: int, limit: int) -> list[Change]:
        """The next changes to pass on, oldest first."""
        rows = self._db.execute(
            "SELECT revision AS position, sku, pence AS value FROM price_changes"
            " WHERE revision > ? ORDER BY revision LIMIT ?",
            (position, limit),
        )
        return [Change(**row) for row in rows]

    def history(self, sku: str) -> list[tuple[str, int]]:
        """Who set each price the product has had, oldest first."""
        rows = self._db.execute(
            "SELECT author, pence FROM price_changes"
            " JOIN revisions ON revisions.id = price_changes.revision"
            " WHERE sku = ? ORDER BY price_changes.id",
            (sku,),
        )
        return [(row["author"], row["pence"]) for row in rows]
