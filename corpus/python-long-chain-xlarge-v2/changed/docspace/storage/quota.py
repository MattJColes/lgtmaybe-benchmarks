"""How much each person stores, and how much they may."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.errors import Invalid, QuotaExceeded
from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Usage:
    owner_id: str
    used: int
    limit: int

    @property
    def percent(self) -> int:
        """Rounded down; a limit of nothing is always full."""
        return 100 if self.limit == 0 else self.used * 100 // self.limit


class StorageUsage:
    """The bytes of saved versions, counted against the owner of their document.

    Drafts and comments are left out: each is limited in size where it is accepted.
    """

    def __init__(self, db: Database, usual_limit: int) -> None:
        self._db = db
        self._usual_limit = usual_limit

    def of(self, owner_id: str) -> Usage:
        row = self._db.one("SELECT bytes, limit_bytes FROM usage WHERE owner_id = ?", owner_id)
        if row is None:
            return Usage(owner_id, 0, self._usual_limit)
        return Usage(owner_id, row["bytes"], self._limit(row["limit_bytes"]))

    def largest(self, count: int) -> list[Usage]:
        """The people who store the most, for the administrator's overview."""
        rows = self._db.all(
            "SELECT owner_id, bytes, limit_bytes FROM usage ORDER BY bytes DESC, owner_id LIMIT ?",
            count,
        )
        return [
            Usage(row["owner_id"], row["bytes"], self._limit(row["limit_bytes"])) for row in rows
        ]

    def charge(self, owner_id: str, size: int) -> None:
        """Count bytes against the owner, or raise and leave the count as it was."""
        with self._db.transaction():
            self._db.run(
                "INSERT INTO usage (owner_id, bytes) VALUES (?, ?) "
                "ON CONFLICT (owner_id) DO UPDATE SET bytes = usage.bytes + excluded.bytes",
                owner_id,
                size,
            )
            usage = self.of(owner_id)
            if usage.used > usage.limit:
                raise QuotaExceeded(f"this needs more than the {usage.limit} bytes allowed")

    def credit(self, owner_id: str, size: int) -> None:
        self._db.run("UPDATE usage SET bytes = bytes - ? WHERE owner_id = ?", size, owner_id)

    def set_limit(self, owner_id: str, limit: int | None) -> None:
        """Give one person their own limit, or None to go back to the usual one.

        A limit below what they already store is allowed: it stops them adding more.
        """
        if limit is not None and limit < 0:
            raise Invalid("a limit cannot be negative")
        self._db.run(
            "INSERT INTO usage (owner_id, limit_bytes) VALUES (?, ?) "
            "ON CONFLICT (owner_id) DO UPDATE SET limit_bytes = excluded.limit_bytes",
            owner_id,
            limit,
        )

    def _limit(self, own: int | None) -> int:
        return self._usual_limit if own is None else own
