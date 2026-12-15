"""Finds documents by title."""

from __future__ import annotations

from docspace.storage.database import Database


class SearchService:
    def __init__(self, db: Database) -> None:
        self._db = db

    def search(self, user_id: str, text: str, limit: int) -> list[dict[str, str]]:
        """Documents the user owns or was given whose title contains the text."""
        pattern = "%" + text.replace("\\", r"\\").replace("%", r"\%").replace("_", r"\_") + "%"
        rows = self._db.all(
            "SELECT id, title FROM documents "
            r"WHERE title LIKE ? ESCAPE '\' "
            "AND (owner_id = ? OR id IN (SELECT item_id FROM grants WHERE user_id = ?)) "
            "ORDER BY updated_at DESC, id LIMIT ?",
            pattern,
            user_id,
            user_id,
            limit,
        )
        return [{"id": row["id"], "title": row["title"]} for row in rows]
