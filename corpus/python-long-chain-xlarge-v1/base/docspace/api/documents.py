"""Handlers for writing and reading documents."""

from __future__ import annotations

from docspace.access.grants import GrantStore
from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.clock import Clock
from docspace.documents.store import Document, DocumentStore
from docspace.documents.versions import VersionStore
from docspace.errors import Invalid, NotFound
from docspace.folders.store import FolderStore
from docspace.storage.database import Database


class DocumentApi:
    def __init__(
        self,
        db: Database,
        clock: Clock,
        folders: FolderStore,
        documents: DocumentStore,
        versions: VersionStore,
        grants: GrantStore,
        policy: AccessPolicy,
        max_body: int,
    ) -> None:
        self._db = db
        self._clock = clock
        self._folders = folders
        self._documents = documents
        self._versions = versions
        self._grants = grants
        self._policy = policy
        self._max_body = max_body

    def create(self, user_id: str, folder_id: str, title: str, body: str) -> dict[str, object]:
        if self._folders.get(folder_id).owner_id != user_id:
            raise NotFound("no such folder")
        self._check_body(body)
        now = self._clock.now()
        with self._db.transaction():
            document = self._documents.add(folder_id, user_id, _title(title), now)
            self._versions.add(document.id, document.version, body, user_id, now)
        return _summary(document)

    def open(self, user_id: str, document_id: str) -> dict[str, object]:
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, Role.READER)
        body = self._versions.body(document.id, document.version)
        return {**_summary(document), "body": body}

    def save(self, user_id: str, document_id: str, body: str, version: int) -> dict[str, object]:
        """Save new text written on top of the given version."""
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, Role.EDITOR)
        self._check_body(body)
        now = self._clock.now()
        with self._db.transaction():
            document = self._documents.update(document.id, version, now)
            self._versions.add(document.id, document.version, body, user_id, now)
        return _summary(document)

    def delete(self, user_id: str, document_id: str) -> None:
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, Role.OWNER)
        with self._db.transaction():
            self._grants.clear_item(document.id)
            self._documents.delete(document.id)

    def _check_body(self, body: str) -> None:
        if len(body) > self._max_body:
            raise Invalid(f"a document can have at most {self._max_body} characters")


def _title(title: str) -> str:
    cleaned = title.strip()
    if not 1 <= len(cleaned) <= 200:
        raise Invalid("a title needs 1 to 200 characters")
    return cleaned


def _summary(document: Document) -> dict[str, object]:
    return {"id": document.id, "title": document.title, "version": document.version}
