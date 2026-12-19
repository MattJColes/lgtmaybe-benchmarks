"""Comments on documents."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from docspace.clock import Clock
from docspace.errors import NotFound
from docspace.ids import new_id
from docspace.storage.database import Database


@dataclass(frozen=True, slots=True)
class Comment:
    id: str
    document_id: str
    parent_id: str | None
    version: int
    author_id: str
    body: str
    created_at: int
    resolved: bool


@dataclass(frozen=True, slots=True)
class Thread:
    """A comment with the replies to it, oldest first."""

    comment: Comment
    replies: list[Comment]


def _comment(row: sqlite3.Row) -> Comment:
    return Comment(
        row["id"],
        row["document_id"],
        row["parent_id"],
        row["version"],
        row["author_id"],
        row["body"],
        row["created_at"],
        row["resolved_at"] is not None,
    )


class CommentStore:
    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock

    def add(self, document_id: str, version: int, author_id: str, body: str) -> Comment:
        """Add a comment to the version its author was reading."""
        return self._insert(document_id, None, version, author_id, body)

    def reply(self, thread: Comment, author_id: str, body: str) -> Comment:
        """Answer a comment. The reply is about the same version as the comment."""
        return self._insert(thread.document_id, thread.id, thread.version, author_id, body)

    def _insert(
        self, document_id: str, parent_id: str | None, version: int, author_id: str, body: str
    ) -> Comment:
        now = self._clock.now()
        comment = Comment(
            new_id(), document_id, parent_id, version, author_id, body, now, resolved=False
        )
        self._db.run(
            "INSERT INTO comments "
            "(id, document_id, parent_id, version, author_id, body, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            comment.id,
            comment.document_id,
            comment.parent_id,
            comment.version,
            comment.author_id,
            comment.body,
            comment.created_at,
        )
        return comment

    def get(self, comment_id: str) -> Comment:
        row = self._db.one("SELECT * FROM comments WHERE id = ?", comment_id)
        if row is None:
            raise NotFound("no such comment")
        return _comment(row)

    def threads(self, document_id: str, *, resolved: bool) -> list[Thread]:
        """The open threads, or the resolved ones, oldest first."""
        rows = self._db.all(
            "SELECT * FROM comments WHERE document_id = ? ORDER BY created_at, rowid", document_id
        )
        comments = [_comment(row) for row in rows]
        threads = {
            comment.id: Thread(comment, [])
            for comment in comments
            if comment.parent_id is None and comment.resolved == resolved
        }
        for comment in comments:
            if comment.parent_id in threads:
                threads[comment.parent_id].replies.append(comment)
        return list(threads.values())

    def resolve(self, comment_id: str) -> None:
        """Mark a thread as dealt with; doing it again keeps the first time."""
        self._db.run(
            "UPDATE comments SET resolved_at = ? WHERE id = ? AND resolved_at IS NULL",
            self._clock.now(),
            comment_id,
        )

    def delete(self, comment_id: str) -> None:
        """Delete a comment and any replies to it."""
        self._db.run("DELETE FROM comments WHERE id = ?", comment_id)
