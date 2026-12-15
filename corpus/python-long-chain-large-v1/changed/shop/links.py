"""Which of the shop's products a supplier's code stands for."""

from __future__ import annotations

import sqlite3


class LinkStore:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def add(self, supplier_id: str, code: str, sku: str) -> None:
        self._db.execute(
            "INSERT INTO supplier_links (supplier_id, code, sku) VALUES (?, ?, ?)"
            " ON CONFLICT (supplier_id, code, sku) DO NOTHING",
            (supplier_id, code, sku),
        )

    def is_linked(self, supplier_id: str, code: str) -> bool:
        row = self._db.execute(
            "SELECT 1 FROM supplier_links WHERE supplier_id = ? AND code = ? LIMIT 1",
            (supplier_id, code),
        ).fetchone()
        return row is not None
