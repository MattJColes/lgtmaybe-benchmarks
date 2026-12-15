"""Document text, stored once however many versions use it."""

from __future__ import annotations

import hashlib

from docspace.storage.database import Database


class BlobStore:
    def __init__(self, db: Database) -> None:
        self._db = db

    def put(self, body: str) -> str:
        digest = hashlib.sha256(body.encode()).hexdigest()
        self._db.run("INSERT OR IGNORE INTO blobs (digest, body) VALUES (?, ?)", digest, body)
        return digest

    def read(self, digest: str) -> str:
        row = self._db.one("SELECT body FROM blobs WHERE digest = ?", digest)
        if row is None:
            raise KeyError(digest)
        return str(row["body"])
