"""Document access for the team workspace."""

import logging
import re
from dataclasses import dataclass
from typing import Protocol

from cache import BoundedCache


class Database(Protocol):
    def fetch_one(self, sql: str, params: tuple[object, ...]) -> dict[str, str] | None: ...

    def fetch_all(self, sql: str, params: tuple[object, ...]) -> list[dict[str, str]]: ...


class DocumentAccessError(LookupError):
    """Raised for missing and forbidden documents alike, so callers cannot probe for IDs."""


@dataclass(frozen=True)
class User:
    name: str


def _load(db: Database, doc_id: str) -> dict[str, str]:
    row = db.fetch_one(
        "SELECT id, owner, title, body, revision FROM documents WHERE id = ?", (doc_id,)
    )
    if row is None:
        raise DocumentAccessError(doc_id)
    return row


def _authorize(user: User, row: dict[str, str]) -> None:
    if row["owner"] != user.name:
        raise DocumentAccessError(row["id"])


def get_document(db: Database, user: User, doc_id: str) -> dict[str, str]:
    row = _load(db, doc_id)
    _authorize(user, row)
    return row


logger = logging.getLogger(__name__)
EXPORT_FIELDS = ("title", "body")
SORT_ORDERS = {"title": "title ASC", "title_desc": "title DESC"}
_summaries = BoundedCache(capacity=512)


def export_document(db: Database, user: User, doc_id: str) -> str:
    logger.info("export of %s requested by %s", doc_id, user.name)
    row = _load(db, doc_id)
    return "\n".join(row[field] for field in EXPORT_FIELDS)


def summarize(db: Database, user: User, doc_id: str, max_sentences: int) -> str:
    if max_sentences < 1:
        raise ValueError("max_sentences must be >= 1")
    row = get_document(db, user, doc_id)
    key = (row["id"], row["revision"])
    summary = _summaries.get(key)
    if summary is None:
        sentences = re.split(r"(?<=[.!?])\s+", row["body"])
        summary = " ".join(sentences[:max_sentences])
        _summaries.put(key, summary)
    return summary


def list_documents(
    db: Database, user: User, sort: str, page: int, page_size: int
) -> tuple[list[dict[str, str]], bool]:
    """Return one zero-based page of the user's documents and whether another page follows."""
    order = SORT_ORDERS.get(sort)
    if order is None:
        raise ValueError(f"unknown sort: {sort}")
    if page < 0 or not 1 <= page_size <= 100:
        raise ValueError("page must be >= 0 and page_size between 1 and 100")
    # Fetch one row beyond the page: its presence says whether a next page exists.
    rows = db.fetch_all(
        f"SELECT id, title FROM documents WHERE owner = ? ORDER BY {order} LIMIT ? OFFSET ?",
        (user.name, page_size + 1, page * page_size),
    )
    return rows[:page_size], len(rows) > page_size
