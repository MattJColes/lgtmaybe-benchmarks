"""Document access for the team workspace."""

from dataclasses import dataclass
from typing import Protocol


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
