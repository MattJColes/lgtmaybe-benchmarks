"""The full-text index: which words are in which documents."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass

from docspace.documents.store import DocumentStore
from docspace.documents.versions import VersionStore
from docspace.storage.database import Database, marks

WORD = re.compile(r"\w+")
LONGEST_TERM = 64
TITLE_WEIGHT = 30
MOST_WEIGHT = 20
READ_TOGETHER = 20


def term_of(word: str) -> str:
    """The form a word is indexed and searched under."""
    return word.casefold()[:LONGEST_TERM]


def terms_in(text: str) -> list[str]:
    return [term_of(word) for word in WORD.findall(text)]


@dataclass(frozen=True, slots=True)
class Hit:
    document_id: str
    folder_id: str
    owner_id: str
    restricted: bool
    title: str


class SearchIndex:
    """Changed documents wait in a queue until the next catch_up, usually within a minute."""

    def __init__(self, db: Database, documents: DocumentStore, versions: VersionStore) -> None:
        self._db = db
        self._documents = documents
        self._versions = versions

    def enqueue(self, document_id: str) -> None:
        self._db.run("INSERT OR IGNORE INTO index_queue (document_id) VALUES (?)", document_id)

    def catch_up(self, limit: int = 200) -> int:
        """Index up to about this many documents from the queue and return how many were done.

        Their texts are read a few at a time, because each can be long.
        """
        done = 0
        while done < limit and (count := self._index_some()):
            done += count
        return done

    def _index_some(self) -> int:
        rows = self._db.all("SELECT document_id FROM index_queue LIMIT ?", READ_TOGETHER)
        waiting = [row["document_id"] for row in rows]
        bodies = self._versions.current_bodies(waiting)
        for document in self._documents.many(waiting):
            with self._db.transaction():
                self._write(document.id, document.title, bodies.get(document.id, ""))
                self._db.run("DELETE FROM index_queue WHERE document_id = ?", document.id)
        return len(waiting)

    def _write(self, document_id: str, title: str, body: str) -> None:
        """Replace a document's postings. A word counts for more in the title than in the text."""
        weights = Counter(terms_in(body))
        for term, count in weights.items():
            weights[term] = min(count, MOST_WEIGHT)
        for term in set(terms_in(title)):
            weights[term] += TITLE_WEIGHT
        self._db.run("DELETE FROM postings WHERE document_id = ?", document_id)
        self._db.run_many(
            "INSERT INTO postings (term, document_id, weight) VALUES (?, ?, ?)",
            [(term, document_id, weight) for term, weight in weights.items()],
        )

    def find(self, terms: Collection[str]) -> list[Hit]:
        """Every document that has all of the terms, the best match first.

        The terms must be different from each other. Hits are returned without regard to who is
        asking, so the list is not cut off here: the first matches may all be hidden from the
        reader, who would then miss later ones. Hits stay small because they carry no text.
        """
        rows = self._db.all(
            "SELECT documents.* FROM postings "
            "JOIN documents ON documents.id = postings.document_id "
            f"WHERE postings.term IN ({marks(terms)}) "
            "GROUP BY documents.id HAVING COUNT(*) = ? "
            "ORDER BY SUM(postings.weight) DESC, documents.updated_at DESC, documents.id",
            *terms,
            len(terms),
        )
        return [
            Hit(
                row["id"],
                row["folder_id"],
                row["owner_id"],
                bool(row["restricted"]),
                row["title"],
            )
            for row in rows
        ]
