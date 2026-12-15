"""Pages of rows that are ordered by their sequence number."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from eventbox.errors import Invalid

MAX_LIMIT = 100
MAX_SEQ = 2**63 - 1


@dataclass(frozen=True, slots=True)
class Page[Item]:
    items: list[Item]
    # Where the next page starts, or None when nothing follows.
    next_after: int | None


def check_position(after: int, limit: int) -> None:
    if not isinstance(after, int) or not 0 <= after <= MAX_SEQ:
        raise Invalid("after must be a sequence number from an earlier page")
    if not isinstance(limit, int) or not 1 <= limit <= MAX_LIMIT:
        raise Invalid(f"limit must be between 1 and {MAX_LIMIT}")


def cut_page[Item](
    rows: list[sqlite3.Row], limit: int, build: Callable[[sqlite3.Row], Item]
) -> Page[Item]:
    """Build a page from a query that asked for one row more than the limit."""
    kept = rows[:limit]
    more = len(rows) > limit
    return Page([build(row) for row in kept], kept[-1]["seq"] if more else None)
