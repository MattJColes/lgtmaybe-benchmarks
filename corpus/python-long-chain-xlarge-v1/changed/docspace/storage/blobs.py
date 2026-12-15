"""Document text, stored once however many versions use it."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Blob:
    digest: str
    size: int


class BlobStore:
    """Texts by their SHA-256, with a count of the versions that use each one."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def put(self, body: str) -> Blob:
        """Take up one use of a text, writing it if no version had it yet."""
        data = body.encode()
        blob = Blob(hashlib.sha256(data).hexdigest(), len(data))
        self._db.run(
            "INSERT INTO blobs (digest, body, size, refs) VALUES (?, ?, ?, 1) "
            "ON CONFLICT (digest) DO UPDATE SET refs = blobs.refs + 1",
            blob.digest,
            body,
            blob.size,
        )
        return blob

    def read(self, digest: str) -> str:
        row = self._db.one("SELECT body FROM blobs WHERE digest = ?", digest)
        if row is None:
            raise KeyError(digest)
        return str(row["body"])

    def release(self, digest: str) -> int:
        """Give up one use of a text and return how many bytes that freed."""
        with self._db.transaction():
            row = self._db.one("SELECT size, refs FROM blobs WHERE digest = ?", digest)
            if row is None:
                raise KeyError(digest)
            if row["refs"] > 1:
                self._db.run("UPDATE blobs SET refs = refs - 1 WHERE digest = ?", digest)
                return 0
            self._db.run("DELETE FROM blobs WHERE digest = ?", digest)
            return int(row["size"])

    def stored_bytes(self) -> int:
        """The size of every text on disk, for the administrator's overview."""
        row = self._db.one("SELECT COALESCE(SUM(size), 0) AS bytes FROM blobs")
        return int(row["bytes"]) if row else 0
