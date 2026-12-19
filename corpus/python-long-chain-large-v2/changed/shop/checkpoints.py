"""Remembers how far each recurring job has got."""

from __future__ import annotations

import sqlite3


class Checkpoints:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def get(self, name: str) -> int:
        """The saved position, or 0 for a job that has not run."""
        row = self._db.execute(
            "SELECT position FROM checkpoints WHERE name = ?", (name,)
        ).fetchone()
        return 0 if row is None else int(row["position"])

    def save(self, name: str, position: int) -> None:
        self._db.execute(
            "INSERT INTO checkpoints (name, position) VALUES (?, ?)"
            " ON CONFLICT (name) DO UPDATE SET position = excluded.position",
            (name, position),
        )
