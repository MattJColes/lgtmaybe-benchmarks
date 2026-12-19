"""Handlers for a document's earlier versions."""

from __future__ import annotations

from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.api.fields import clean_line, page_size
from docspace.documents.history import HistoryService
from docspace.documents.store import Document, DocumentStore
from docspace.users import UserStore

LONGEST_LABEL = 100


class HistoryApi:
    def __init__(
        self,
        users: UserStore,
        documents: DocumentStore,
        history: HistoryService,
        policy: AccessPolicy,
    ) -> None:
        self._users = users
        self._documents = documents
        self._history = history
        self._policy = policy

    def versions(
        self, user_id: str, document_id: str, before: int | None = None, limit: int = 50
    ) -> list[dict[str, object]]:
        """The latest versions, or those below a number to see further back."""
        document = self._allowed(user_id, document_id, Role.READER)
        versions = self._history.page(document, before, page_size(limit, 100))
        authors = self._users.many(version.author_id for version in versions)
        return [
            {
                "number": version.number,
                "author": authors[version.author_id].name,
                "saved_at": version.created_at,
                "written_at": version.authored_at,
                "label": version.label,
                "current": version.number == document.version,
            }
            for version in versions
        ]

    def version(self, user_id: str, document_id: str, number: int) -> dict[str, object]:
        document = self._allowed(user_id, document_id, Role.READER)
        return {"number": number, "body": self._history.body(document, number)}

    def compare(self, user_id: str, document_id: str, old: int, new: int) -> list[str]:
        return self._history.compare(self._allowed(user_id, document_id, Role.READER), old, new)

    def restore(
        self, user_id: str, document_id: str, number: int, version: int
    ) -> dict[str, object]:
        """Go back to an earlier text, given the version that is on the person's screen."""
        document = self._allowed(user_id, document_id, Role.EDITOR)
        restored = self._history.restore(document, number, user_id, version)
        return {"id": restored.id, "version": restored.version}

    def label(self, user_id: str, document_id: str, number: int, label: str | None) -> None:
        """Name a version such as "Sent to the board", or pass None to remove its name."""
        document = self._allowed(user_id, document_id, Role.EDITOR)
        if label is not None:
            label = clean_line(label, "a label", LONGEST_LABEL)
        self._history.label(document, number, label)

    def _allowed(self, user_id: str, document_id: str, needed: Role) -> Document:
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, needed)
        return document
