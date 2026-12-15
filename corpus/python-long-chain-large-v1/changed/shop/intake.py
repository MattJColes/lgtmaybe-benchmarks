"""Takes in one batch of a supplier's rows."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from shop.drafts import DraftStore, draft_products
from shop.feeds.files import RawRow
from shop.feeds.rows import RowProblem, read_row
from shop.offers import OfferStore
from shop.suppliers import Supplier


@dataclass(frozen=True, slots=True)
class Problem:
    row: int
    reason: str


@dataclass(frozen=True, slots=True)
class Intake:
    """What became of a batch: the products whose offers were saved and the codes drafted."""

    position: int
    skus: frozenset[str]
    drafted: frozenset[str]
    problems: tuple[Problem, ...]


class IntakeDesk:
    def __init__(self, offers: OfferStore, drafts: DraftStore) -> None:
        self._offers = offers
        self._drafts = drafts

    def take(self, supplier: Supplier, batch: Sequence[RawRow]) -> Intake:
        """Save what can be saved from a batch of at least one row."""
        rows, problems = [], []
        for raw in batch:
            try:
                rows.append(read_row(raw, supplier))
            except RowProblem as problem:
                problems.append(Problem(raw.number, str(problem)))
        skus = self._offers.save(supplier.id, rows)
        new = [row for row in rows if not skus[row.code]]
        self._drafts.save(draft_products(new, supplier))
        return Intake(
            position=batch[-1].number,
            skus=frozenset(sku for matched in skus.values() for sku in matched),
            drafted=frozenset(row.code for row in new),
            problems=tuple(problems),
        )
