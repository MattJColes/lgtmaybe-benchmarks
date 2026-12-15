"""Imports a supplier's feed file."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import batched

from shop.checkpoints import Checkpoints
from shop.db import start_revision
from shop.feeds.files import RawRow
from shop.intake import IntakeDesk, Problem
from shop.page_cache import PageCache
from shop.pricing import Repricer
from shop.suppliers import Supplier

BATCH_SIZE = 500


@dataclass(slots=True)
class ImportResult:
    """What one import did. skipped counts the rows earlier imports had reached."""

    file_name: str
    skipped: int
    rows: int = 0
    updated: set[str] = field(default_factory=set)
    drafted: set[str] = field(default_factory=set)
    unpriced: set[str] = field(default_factory=set)
    problems: list[Problem] = field(default_factory=list)


class FeedImporter:
    def __init__(
        self,
        db: sqlite3.Connection,
        desk: IntakeDesk,
        repricer: Repricer,
        checkpoints: Checkpoints,
        cache: PageCache,
    ) -> None:
        self._db = db
        self._desk = desk
        self._repricer = repricer
        self._checkpoints = checkpoints
        self._cache = cache

    def run(
        self, supplier: Supplier, file_name: str, raws: Sequence[RawRow], author: str
    ) -> ImportResult:
        """Import a file from where the last import of it stopped.

        Suppliers add rows to the end of a file and send it again; they start a new file
        rather than rewrite rows. Each batch is saved with its checkpoint, so an import that
        is cut short carries on from the batch it was working on.
        The result covers this call only: problems and missing rates found in batches that a
        cut-short import had saved are not stored, so they are not reported again.
        """
        job = f"feed/{supplier.id}/{file_name}"
        start = self._checkpoints.get(job)
        result = ImportResult(file_name, skipped=min(start, len(raws)))
        for batch in batched(raws[start:], BATCH_SIZE):
            with self._db:
                intake = self._desk.take(supplier, batch)
                if intake.skus:
                    revision = start_revision(self._db, author)
                    unpriced = self._repricer.run(intake.skus, revision)
                    result.unpriced = (result.unpriced - intake.skus) | unpriced
                self._checkpoints.save(job, intake.position)
            # An offer can change the stock, price and picture on any page that lists it.
            self._cache.clear()
            result.rows += len(batch)
            result.updated |= intake.skus
            result.drafted |= intake.drafted
            result.problems += intake.problems
        return result
