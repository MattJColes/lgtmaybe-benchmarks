"""Writes the activity log as people work."""

from __future__ import annotations

from docspace.activity.events import EventKind, EventLog, NewEvent
from docspace.clock import Clock
from docspace.documents.comments import Comment
from docspace.documents.store import Document
from docspace.folders.store import Folder


class Recorder:
    def __init__(self, log: EventLog, clock: Clock) -> None:
        self._log = log
        self._clock = clock

    def document(self, kind: EventKind, document: Document, actor_id: str) -> None:
        """Record a change to a document, as it is after the change."""
        self._log.append(
            NewEvent(
                kind,
                actor_id,
                scope=document.folder_id,
                title=document.title,
                document_id=document.id,
                version=document.version,
            ),
            self._clock.now(),
        )

    def comment(self, comment: Comment, document: Document) -> None:
        self._log.append(
            NewEvent(
                EventKind.COMMENTED,
                comment.author_id,
                scope=document.folder_id,
                title=document.title,
                document_id=document.id,
                version=comment.version,
            ),
            comment.created_at,
        )

    def folder(self, kind: EventKind, folder: Folder, actor_id: str) -> None:
        self._log.append(
            NewEvent(kind, actor_id, scope=folder.id, title=folder.name), self._clock.now()
        )
