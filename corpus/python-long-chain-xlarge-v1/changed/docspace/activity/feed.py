"""The workspace's activity feed."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.access.policy import AccessPolicy
from docspace.activity.events import Event, EventLog
from docspace.documents.store import Document, DocumentStore

SCANNED = 500


@dataclass(frozen=True, slots=True)
class FeedPage:
    """Some events, newest first, and where to carry on; next is None if none are older."""

    events: list[Event]
    next: int | None


class ActivityFeed:
    def __init__(self, log: EventLog, documents: DocumentStore, policy: AccessPolicy) -> None:
        self._log = log
        self._documents = documents
        self._policy = policy

    def page(self, user_id: str, before: int | None, limit: int) -> FeedPage:
        """The latest events the person may see.

        One call looks at a limited stretch of the log. Somebody who can see little of it may
        get a short page, or an empty one, that still says where to carry on.
        """
        stretch = self._log.page(before, SCANNED + 1)
        documents = self._documents.many(
            event.document_id for event in stretch if event.document_id
        )
        known = {document.id for document in documents}
        readable = {document.id for document in self._policy.readable(user_id, documents)}
        shown: list[Event] = []
        for event in stretch[:SCANNED]:
            if event.document_id in known:
                visible = event.document_id in readable
            else:
                visible = self._policy.is_open_to(user_id, event.scope)
            if visible:
                shown.append(event)
            if len(shown) == limit:
                return FeedPage(shown, None if event is stretch[-1] else event.seq)
        return FeedPage(shown, stretch[SCANNED - 1].seq if len(stretch) > SCANNED else None)

    def document_page(self, document: Document, before: int | None, limit: int) -> FeedPage:
        """What happened to one document, for somebody already known to have access to it."""
        events = self._log.about(document.id, before, limit + 1)
        shown = events[:limit]
        return FeedPage(shown, shown[-1].seq if len(events) > limit else None)
