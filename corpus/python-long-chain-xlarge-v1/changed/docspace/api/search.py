"""Handler for the search box."""

from __future__ import annotations

from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.api.fields import checked_text, page_size
from docspace.errors import Invalid
from docspace.search.index import terms_in
from docspace.search.service import SearchService

MAX_RESULTS = 50
MAX_WORDS = 10
LONGEST_SEARCH = 500


class SearchApi:
    def __init__(self, search: SearchService, policy: AccessPolicy) -> None:
        self._search = search
        self._policy = policy

    def search(
        self, user_id: str, text: str, limit: int = 20, folder_id: str | None = None
    ) -> list[dict[str, str]]:
        """Documents that have every word of the text, in a folder if one is given."""
        words = set(terms_in(checked_text(text, LONGEST_SEARCH)))
        if not 1 <= len(words) <= MAX_WORDS:
            raise Invalid(f"type 1 to {MAX_WORDS} words to search for")
        if folder_id is not None:
            self._policy.require_folder(user_id, folder_id, Role.READER)
        results = self._search.search(user_id, text, page_size(limit, MAX_RESULTS), folder_id)
        return [
            {"id": result.document_id, "title": result.title, "snippet": result.snippet}
            for result in results
        ]
