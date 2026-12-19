"""Finds documents by the words in them."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from itertools import islice

from docspace.documents.versions import VersionStore
from docspace.folders.tree import FolderTree
from docspace.search.index import WORD, SearchIndex, term_of, terms_in
from docspace.search.visibility import Visibility

SNIPPET_LENGTH = 160


@dataclass(frozen=True, slots=True)
class SearchResult:
    document_id: str
    title: str
    snippet: str


def snippet(body: str, terms: Collection[str]) -> str:
    """A piece of the text around the first matching word, or its start if none matches.

    Words are compared one by one because folding case can change the length of a text, which
    would shift every position after it.
    """
    matches = (found.start() for found in WORD.finditer(body) if term_of(found[0]) in terms)
    start = max(0, next(matches, 0) - SNIPPET_LENGTH // 4)
    piece = " ".join(body[start : start + SNIPPET_LENGTH].split())
    before = "..." if start > 0 else ""
    after = "..." if start + SNIPPET_LENGTH < len(body) else ""
    return f"{before}{piece}{after}"


class SearchService:
    def __init__(
        self,
        index: SearchIndex,
        versions: VersionStore,
        visibility: Visibility,
        tree: FolderTree,
    ) -> None:
        self._index = index
        self._versions = versions
        self._visibility = visibility
        self._tree = tree

    def search(
        self, user_id: str, text: str, limit: int, within: str | None = None
    ) -> list[SearchResult]:
        """The best matches the person can open, anywhere or in one folder and below."""
        terms = frozenset(terms_in(text))
        hits = self._index.find(terms)
        if within is not None:
            inside = self._tree.below(within)
            hits = [hit for hit in hits if hit.folder_id in inside]
        view = self._visibility.for_reader(user_id)
        page = list(islice(filter(view.sees, hits), limit))
        bodies = self._versions.current_bodies([hit.document_id for hit in page])
        return [
            SearchResult(
                hit.document_id, hit.title, snippet(bodies.get(hit.document_id, ""), terms)
            )
            for hit in page
        ]
