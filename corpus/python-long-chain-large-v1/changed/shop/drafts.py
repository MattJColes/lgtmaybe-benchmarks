"""Products a supplier offers that the shop does not list yet."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass

from shop.feeds.rows import FeedRow
from shop.suppliers import Supplier

UNSORTED = "unsorted"


class UnknownDraft(Exception):
    """The supplier has no draft with this code."""


@dataclass(frozen=True, slots=True)
class Draft:
    supplier_id: str
    code: str
    name: str
    category: str


def draft_products(rows: Iterable[FeedRow], supplier: Supplier) -> list[Draft]:
    """Suggest a listing for each row, ready for staff to accept."""
    return [
        Draft(
            supplier_id=supplier.id,
            code=row.code,
            name=row.name,
            category=supplier.category_for(row.category) or UNSORTED,
        )
        for row in rows
    ]


class DraftStore:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def save(self, drafts: Iterable[Draft]) -> None:
        self._db.executemany(
            "INSERT INTO drafts (supplier_id, code, name, category) VALUES (?, ?, ?, ?)"
            " ON CONFLICT (supplier_id, code) DO UPDATE SET name = excluded.name,"
            " category = excluded.category",
            [(draft.supplier_id, draft.code, draft.name, draft.category) for draft in drafts],
        )

    def get(self, supplier_id: str, code: str) -> Draft:
        row = self._db.execute(
            "SELECT supplier_id, code, name, category FROM drafts"
            " WHERE supplier_id = ? AND code = ?",
            (supplier_id, code),
        ).fetchone()
        if row is None:
            raise UnknownDraft(code)
        return Draft(**row)

    def from_supplier(self, supplier_id: str) -> list[Draft]:
        rows = self._db.execute(
            "SELECT supplier_id, code, name, category FROM drafts"
            " WHERE supplier_id = ? ORDER BY code",
            (supplier_id,),
        )
        return [Draft(**row) for row in rows]

    def remove(self, supplier_id: str, code: str) -> None:
        """Remove a draft once its code is linked. Codes without one are ignored."""
        self._db.execute(
            "DELETE FROM drafts WHERE supplier_id = ? AND code = ?", (supplier_id, code)
        )
