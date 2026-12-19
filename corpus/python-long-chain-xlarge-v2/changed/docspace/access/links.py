"""Links that let anyone who has them read one document."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass

from docspace.clock import Clock
from docspace.errors import Invalid, NotFound
from docspace.storage.database import Database

MOST_LINKS = 20


@dataclass(frozen=True, slots=True)
class NewLink:
    """A link as its creator sees it, the only time its token is available."""

    token: str
    expires_at: int


@dataclass(frozen=True, slots=True)
class Link:
    """A link as it is listed. Its id is the token's digest, which cannot open anything."""

    id: str
    document_id: str
    created_by: str
    expires_at: int
    opened: int


def _digest(token: str) -> str:
    """Tokens are long and random, so a plain hash is enough to keep them safe at rest."""
    return hashlib.sha256(token.encode()).hexdigest()


class LinkService:
    def __init__(self, db: Database, clock: Clock, longest: int) -> None:
        self._db = db
        self._clock = clock
        self._longest = longest

    def create(self, document_id: str, created_by: str, lasts: int | None = None) -> NewLink:
        """Make a link that lasts as long as asked, up to the longest the workspace allows."""
        if len(self.for_document(document_id)) >= MOST_LINKS:
            raise Invalid(f"a document can have at most {MOST_LINKS} working links")
        lasts = self._longest if lasts is None else min(lasts, self._longest)
        link = NewLink(secrets.token_urlsafe(32), self._clock.after(lasts))
        self._db.run(
            "INSERT INTO links (token_digest, document_id, created_by, expires_at) "
            "VALUES (?, ?, ?, ?)",
            _digest(link.token),
            document_id,
            created_by,
            link.expires_at,
        )
        return link

    def follow(self, token: str) -> str:
        """Count one use of a link and return the id of the document it opens."""
        link_id = _digest(token)
        used = self._db.run(
            "UPDATE links SET opened = opened + 1 WHERE token_digest = ? AND expires_at > ?",
            link_id,
            self._clock.now(),
        )
        row = self._db.one("SELECT document_id FROM links WHERE token_digest = ?", link_id)
        if not used or row is None:
            raise NotFound("this link does not work any more")
        return str(row["document_id"])

    def for_document(self, document_id: str) -> list[Link]:
        """The document's working links, the one that ends first at the top."""
        rows = self._db.all(
            "SELECT * FROM links WHERE document_id = ? AND expires_at > ? "
            "ORDER BY expires_at, token_digest",
            document_id,
            self._clock.now(),
        )
        return [
            Link(
                row["token_digest"],
                row["document_id"],
                row["created_by"],
                row["expires_at"],
                row["opened"],
            )
            for row in rows
        ]

    def revoke(self, document_id: str, link_id: str) -> bool:
        removed = self._db.run(
            "DELETE FROM links WHERE token_digest = ? AND document_id = ?", link_id, document_id
        )
        return removed > 0

    def forget_expired(self) -> int:
        return self._db.run("DELETE FROM links WHERE expires_at <= ?", self._clock.now())
