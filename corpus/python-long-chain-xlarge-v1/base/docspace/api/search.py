"""Handler for the search box."""

from __future__ import annotations

from docspace.errors import Invalid
from docspace.search.service import SearchService

MAX_RESULTS = 50


class SearchApi:
    def __init__(self, search: SearchService) -> None:
        self._search = search

    def search(self, user_id: str, text: str, limit: int = 20) -> list[dict[str, str]]:
        if not text.strip():
            raise Invalid("type something to search for")
        if not 1 <= limit <= MAX_RESULTS:
            raise Invalid(f"limit must be between 1 and {MAX_RESULTS}")
        return self._search.search(user_id, text.strip(), limit)
