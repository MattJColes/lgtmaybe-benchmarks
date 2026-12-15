"""Handlers for storage limits, legal holds and retention rules."""

from __future__ import annotations

from docspace.api.fields import clean_line
from docspace.documents.holds import HoldStore
from docspace.documents.retention import RetentionRules
from docspace.documents.store import DocumentStore
from docspace.errors import NotAllowed
from docspace.folders.store import FolderStore
from docspace.storage.blobs import BlobStore
from docspace.storage.quota import StorageUsage, Usage
from docspace.users import UserStore

LISTED_OWNERS = 20
LONGEST_REASON = 500


class AdminApi:
    """For administrators only, apart from my_storage.

    Administrators manage documents and folders by id without being able to open them.
    """

    def __init__(
        self,
        users: UserStore,
        folders: FolderStore,
        documents: DocumentStore,
        blobs: BlobStore,
        usage: StorageUsage,
        holds: HoldStore,
        rules: RetentionRules,
    ) -> None:
        self._users = users
        self._folders = folders
        self._documents = documents
        self._blobs = blobs
        self._usage = usage
        self._holds = holds
        self._rules = rules

    def my_storage(self, user_id: str) -> dict[str, int]:
        return _storage(self._usage.of(user_id))

    def storage(self, user_id: str) -> dict[str, object]:
        """What the workspace stores, and the people who store the most."""
        self._require_admin(user_id)
        largest = self._usage.largest(LISTED_OWNERS)
        owners = self._users.many(usage.owner_id for usage in largest)
        return {
            "stored_bytes": self._blobs.stored_bytes(),
            "largest": [
                {"name": owners[usage.owner_id].name, **_storage(usage)} for usage in largest
            ],
        }

    def set_storage_limit(self, user_id: str, owner_id: str, limit: int | None) -> None:
        self._require_admin(user_id)
        self._usage.set_limit(self._users.get(owner_id).id, limit)

    def hold(self, user_id: str, document_id: str, reason: str) -> None:
        """Keep a document and all its versions until the hold is lifted."""
        self._require_admin(user_id)
        document = self._documents.get(document_id)
        self._holds.place(document.id, user_id, clean_line(reason, "a reason", LONGEST_REASON))

    def lift_hold(self, user_id: str, document_id: str) -> None:
        self._require_admin(user_id)
        self._holds.lift(document_id)

    def holds(self, user_id: str) -> list[dict[str, object]]:
        self._require_admin(user_id)
        holds = self._holds.all()
        people = self._users.many(hold.placed_by for hold in holds)
        return [
            {
                "document_id": hold.document_id,
                "reason": hold.reason,
                "placed_by": people[hold.placed_by].name,
                "placed_at": hold.placed_at,
            }
            for hold in holds
        ]

    def keep_versions(self, user_id: str, folder_id: str, days: int | None) -> None:
        """Set how long a folder keeps old versions, or None to follow the folder above."""
        self._require_admin(user_id)
        folder = self._folders.get(folder_id)
        if days is None:
            self._rules.clear(folder.id)
        else:
            self._rules.set(folder.id, days)

    def retention(self, user_id: str) -> list[dict[str, object]]:
        """The folders that have a rule of their own, by name."""
        self._require_admin(user_id)
        rules = self._rules.all()
        folders = sorted(self._folders.many(rules).values(), key=lambda item: (item.name, item.id))
        return [
            {"folder_id": folder.id, "name": folder.name, "days": rules[folder.id]}
            for folder in folders
        ]

    def _require_admin(self, user_id: str) -> None:
        if not self._users.get(user_id).admin:
            raise NotAllowed("only an administrator can do this")


def _storage(usage: Usage) -> dict[str, int]:
    return {"used": usage.used, "limit": usage.limit, "percent": usage.percent}
