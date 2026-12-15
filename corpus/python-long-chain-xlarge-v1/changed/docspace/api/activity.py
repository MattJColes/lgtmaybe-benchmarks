"""Handlers for the activity feed, the inbox and what goes into it."""

from __future__ import annotations

from collections.abc import Collection

from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.activity.feed import ActivityFeed, FeedPage
from docspace.activity.grouping import by_day
from docspace.api.fields import page_size
from docspace.documents.store import DocumentStore
from docspace.errors import Invalid
from docspace.notifications import LISTED, Inbox, NoticeKind, Preferences, PreferenceStore
from docspace.users import UserStore

LARGEST_PAGE = 100


class ActivityApi:
    def __init__(
        self,
        users: UserStore,
        documents: DocumentStore,
        feed: ActivityFeed,
        inbox: Inbox,
        preferences: PreferenceStore,
        policy: AccessPolicy,
    ) -> None:
        self._users = users
        self._documents = documents
        self._feed = feed
        self._inbox = inbox
        self._preferences = preferences
        self._policy = policy

    def feed(self, user_id: str, before: int | None = None, limit: int = 30) -> dict[str, object]:
        """What happened lately, by day. Pass next back as before to see what came earlier."""
        return self._show(self._feed.page(user_id, before, page_size(limit, LARGEST_PAGE)))

    def document(
        self, user_id: str, document_id: str, before: int | None = None, limit: int = 30
    ) -> dict[str, object]:
        """The same for one document, shown beside its text."""
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, Role.READER)
        limit = page_size(limit, LARGEST_PAGE)
        return self._show(self._feed.document_page(document, before, limit))

    def inbox(self, user_id: str, *, unread_only: bool = False) -> list[dict[str, object]]:
        notices = self._inbox.notices(user_id, unread_only=unread_only)
        actors = self._users.many(notice.actor_id for notice in notices)
        return [
            {
                "id": notice.id,
                "kind": notice.kind.value,
                "document_id": notice.document.id,
                "title": notice.document.title,
                "actor": actors[notice.actor_id].name,
                "at": notice.created_at,
                "read": notice.read,
            }
            for notice in notices
        ]

    def mark_read(self, user_id: str, notice_ids: Collection[str]) -> int:
        if len(notice_ids) > LISTED:
            raise Invalid(f"mark at most {LISTED} notices at once")
        return self._inbox.mark_read(user_id, notice_ids)

    def preferences(self, user_id: str) -> dict[str, object]:
        preferences = self._preferences.get(user_id)
        return {
            "digests": preferences.digests,
            "muted": sorted(kind.value for kind in preferences.muted),
        }

    def set_preferences(self, user_id: str, *, digests: bool, muted: Collection[str]) -> None:
        """Choose whether to get digests, and which kinds of notice to leave out."""
        try:
            kinds = frozenset(NoticeKind(kind) for kind in muted)
        except ValueError as error:
            raise Invalid("there is no such kind of notice") from error
        self._preferences.set(user_id, Preferences(digests, kinds))

    def _show(self, page: FeedPage) -> dict[str, object]:
        actors = self._users.many(event.actor_id for event in page.events)
        days = [
            {
                "day": day.isoformat(),
                "events": [
                    {
                        "kind": event.kind.value,
                        "actor": actors[event.actor_id].name,
                        "document_id": event.document_id,
                        "title": event.title,
                        "at": event.at,
                    }
                    for event in events
                ],
            }
            for day, events in by_day(page.events).items()
        ]
        return {"days": days, "next": page.next}
