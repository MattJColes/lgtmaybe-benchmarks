"""Changes to documents, each kept together with everything that follows from it."""

from __future__ import annotations

from docspace.access.grants import GrantStore
from docspace.activity.events import EventKind
from docspace.activity.recorder import Recorder
from docspace.clock import Clock
from docspace.documents.holds import HoldStore
from docspace.documents.store import Document, DocumentStore
from docspace.documents.versions import VersionStore
from docspace.notifications import NoticeKind, Notifier
from docspace.search.index import SearchIndex
from docspace.storage.database import Database


class Editor:
    """Writes documents. Callers check beforehand that the person may do it."""

    def __init__(
        self,
        db: Database,
        clock: Clock,
        documents: DocumentStore,
        versions: VersionStore,
        grants: GrantStore,
        holds: HoldStore,
        index: SearchIndex,
        recorder: Recorder,
        notifier: Notifier,
    ) -> None:
        self._db = db
        self._clock = clock
        self._documents = documents
        self._versions = versions
        self._grants = grants
        self._holds = holds
        self._index = index
        self._recorder = recorder
        self._notifier = notifier

    def create(self, author_id: str, folder_id: str, title: str, body: str) -> Document:
        """Start a document that belongs to its author, who watches it from then on."""
        now = self._clock.now()
        with self._db.transaction():
            document = self._documents.add(folder_id, author_id, title, now)
            self._versions.add(document, body, author_id, now, authored_at=now)
            self._index.enqueue(document.id)
            self._notifier.watch(document.id, author_id)
            self._recorder.document(EventKind.CREATED, document, author_id)
        return document

    def save(
        self,
        document_id: str,
        body: str,
        author_id: str,
        seen: int,
        *,
        authored_at: int | None = None,
        kind: EventKind = EventKind.SAVED,
    ) -> Document:
        """Add a version on top of the one the author had seen."""
        now = self._clock.now()
        with self._db.transaction():
            document = self._documents.advance(document_id, seen, now)
            self._versions.add(
                document, body, author_id, now, now if authored_at is None else authored_at
            )
            self._index.enqueue(document.id)
            self._recorder.document(kind, document, author_id)
            self._notifier.tell_watchers(NoticeKind.EDITED, document, author_id)
        return document

    def copy(self, author_id: str, source: Document, folder_id: str) -> Document:
        """Start a new document from the current text of another, without its shares."""
        body = self._versions.body(source.id, source.version)
        return self.create(author_id, folder_id, f"Copy of {source.title}"[:200], body)

    def rename(self, document_id: str, title: str, actor_id: str) -> Document:
        with self._db.transaction():
            document = self._documents.rename(document_id, title)
            self._index.enqueue(document.id)
            self._recorder.document(EventKind.RENAMED, document, actor_id)
        return document

    def move(self, document_id: str, folder_id: str, actor_id: str) -> Document:
        """Put a document in another folder.

        Roles are remembered for folders only, so none of them are out of date after this.
        """
        with self._db.transaction():
            document = self._documents.move(document_id, folder_id)
            self._recorder.document(EventKind.MOVED, document, actor_id)
        return document

    def delete(self, document: Document, actor_id: str) -> None:
        """Delete a document for good, unless a legal hold keeps it."""
        with self._db.transaction():
            self._holds.check(document.id)
            self._versions.delete(document.owner_id, self._versions.of_document(document.id))
            self._grants.clear_item(document.id)
            self._documents.delete(document.id)
            self._recorder.document(EventKind.DELETED, document, actor_id)
