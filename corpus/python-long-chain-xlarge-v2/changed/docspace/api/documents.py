"""Handlers for writing and reading documents."""

from __future__ import annotations

from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.api.fields import checked_text, clean_line
from docspace.documents.drafts import DraftStore
from docspace.documents.editing import Editor
from docspace.documents.store import Document, DocumentStore
from docspace.documents.versions import VersionStore
from docspace.storage.database import Database

LONGEST_TITLE = 200


class DocumentApi:
    def __init__(
        self,
        db: Database,
        documents: DocumentStore,
        versions: VersionStore,
        drafts: DraftStore,
        editor: Editor,
        policy: AccessPolicy,
        max_body: int,
    ) -> None:
        self._db = db
        self._documents = documents
        self._versions = versions
        self._drafts = drafts
        self._editor = editor
        self._policy = policy
        self._max_body = max_body

    def create(self, user_id: str, folder_id: str, title: str, body: str) -> dict[str, object]:
        self._policy.require_folder(user_id, folder_id, Role.EDITOR)
        title = clean_line(title, "a title", LONGEST_TITLE)
        body = checked_text(body, self._max_body)
        return _summary(self._editor.create(user_id, folder_id, title, body))

    def open(self, user_id: str, document_id: str) -> dict[str, object]:
        document = self._allowed(user_id, document_id, Role.READER)
        return {
            **_summary(document),
            "restricted": document.restricted,
            "body": self._versions.body(document.id, document.version),
        }

    def save(self, user_id: str, document_id: str, body: str, version: int) -> dict[str, object]:
        """Save new text written on top of the given version."""
        document = self._allowed(user_id, document_id, Role.EDITOR)
        body = checked_text(body, self._max_body)
        return _summary(self._editor.save(document.id, body, user_id, version))

    def rename(self, user_id: str, document_id: str, title: str) -> dict[str, object]:
        document = self._allowed(user_id, document_id, Role.EDITOR)
        title = clean_line(title, "a title", LONGEST_TITLE)
        return _summary(self._editor.rename(document.id, title, user_id))

    def move(self, user_id: str, document_id: str, folder_id: str) -> dict[str, object]:
        """Move a document, which opens it to the people of the other folder."""
        document = self._allowed(user_id, document_id, Role.OWNER)
        self._policy.require_folder(user_id, folder_id, Role.EDITOR)
        return _summary(self._editor.move(document.id, folder_id, user_id))

    def copy(self, user_id: str, document_id: str, folder_id: str) -> dict[str, object]:
        """Copy the current text into a new document that belongs to the person copying."""
        document = self._allowed(user_id, document_id, Role.READER)
        self._policy.require_folder(user_id, folder_id, Role.EDITOR)
        return _summary(self._editor.copy(user_id, document, folder_id))

    def restrict(self, user_id: str, document_id: str, restricted: bool) -> None:
        """Keep a document to the people it is shared with directly, or stop doing so."""
        document = self._allowed(user_id, document_id, Role.OWNER)
        self._documents.restrict(document.id, restricted)

    def delete(self, user_id: str, document_id: str) -> None:
        document = self._allowed(user_id, document_id, Role.OWNER)
        self._editor.delete(document, user_id)

    def autosave(self, user_id: str, document_id: str, body: str) -> dict[str, object]:
        """Keep text that is still being written, for its author only."""
        document = self._allowed(user_id, document_id, Role.EDITOR)
        draft = self._drafts.write(document.id, user_id, checked_text(body, self._max_body))
        return {"saved_at": draft.saved_at}

    def draft(self, user_id: str, document_id: str) -> dict[str, object]:
        document = self._allowed(user_id, document_id, Role.EDITOR)
        draft = self._drafts.get(document.id, user_id)
        return {"body": draft.body, "saved_at": draft.saved_at}

    def my_drafts(self, user_id: str) -> list[dict[str, object]]:
        """The person's unpublished drafts of documents they can still open."""
        drafts = self._drafts.by_author(user_id)
        documents = {
            document.id: document
            for document in self._policy.readable(
                user_id, self._documents.many(draft.document_id for draft in drafts)
            )
        }
        return [
            {
                "document_id": draft.document_id,
                "title": documents[draft.document_id].title,
                "saved_at": draft.saved_at,
            }
            for draft in drafts
            if draft.document_id in documents
        ]

    def publish(self, user_id: str, document_id: str) -> dict[str, object]:
        """Turn the person's draft into the document's next version."""
        document = self._allowed(user_id, document_id, Role.EDITOR)
        with self._db.transaction():
            draft = self._drafts.get(document.id, user_id)
            seen = self._versions.number_at(document.id, draft.saved_at)
            document = self._editor.save(document.id, draft.body, user_id, seen)
            self._drafts.discard(document.id, user_id)
        return _summary(document)

    def discard(self, user_id: str, document_id: str) -> None:
        document = self._allowed(user_id, document_id, Role.EDITOR)
        self._drafts.discard(document.id, user_id)

    def _allowed(self, user_id: str, document_id: str, needed: Role) -> Document:
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, needed)
        return document


def _summary(document: Document) -> dict[str, object]:
    return {"id": document.id, "title": document.title, "version": document.version}
