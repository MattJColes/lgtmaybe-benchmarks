"""Handlers for folders."""

from __future__ import annotations

from docspace.access.grants import GrantStore
from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.activity.events import EventKind
from docspace.activity.recorder import Recorder
from docspace.api.fields import clean_line
from docspace.clock import Clock
from docspace.documents.store import DocumentStore
from docspace.errors import Invalid
from docspace.folders.store import FolderStore
from docspace.folders.tree import FolderTree
from docspace.storage.database import Database

LONGEST_NAME = 100


class FolderApi:
    def __init__(
        self,
        db: Database,
        clock: Clock,
        folders: FolderStore,
        tree: FolderTree,
        documents: DocumentStore,
        grants: GrantStore,
        policy: AccessPolicy,
        recorder: Recorder,
    ) -> None:
        self._db = db
        self._clock = clock
        self._folders = folders
        self._tree = tree
        self._documents = documents
        self._grants = grants
        self._policy = policy
        self._recorder = recorder

    def create(self, user_id: str, name: str, parent_id: str | None = None) -> dict[str, object]:
        """Start a folder at the top, which anyone can do, or inside one the person can edit."""
        if parent_id is not None:
            self._policy.require_folder(user_id, parent_id, Role.EDITOR)
            self._tree.check_depth(parent_id)
        name = clean_line(name, "a folder name", LONGEST_NAME)
        with self._db.transaction():
            folder = self._folders.add(name, user_id, parent_id, self._clock.now())
            self._recorder.folder(EventKind.CREATED, folder, user_id)
        return {"id": folder.id, "name": folder.name}

    def mine(self, user_id: str) -> list[dict[str, object]]:
        """Where the person's own folders start."""
        return [{"id": folder.id, "name": folder.name} for folder in self._folders.top_of(user_id)]

    def open(self, user_id: str, folder_id: str) -> dict[str, object]:
        """A folder's contents, without the restricted documents the person cannot open."""
        self._policy.require_folder(user_id, folder_id, Role.READER)
        folder = self._folders.get(folder_id)
        documents = self._policy.readable(user_id, self._documents.in_folder(folder.id))
        return {
            "id": folder.id,
            "name": folder.name,
            "folders": [
                {"id": child.id, "name": child.name} for child in self._folders.children(folder.id)
            ],
            "documents": [{"id": document.id, "title": document.title} for document in documents],
        }

    def path(self, user_id: str, folder_id: str) -> list[dict[str, str]]:
        """The folders from the highest one the person can open down to this one."""
        self._policy.require_folder(user_id, folder_id, Role.READER)
        path = []
        for folder in self._tree.lineage(folder_id):
            if not self._policy.is_open_to(user_id, folder.id):
                break
            path.append({"id": folder.id, "name": folder.name})
        return path[::-1]

    def rename(self, user_id: str, folder_id: str, name: str) -> None:
        self._policy.require_folder(user_id, folder_id, Role.EDITOR)
        self._folders.rename(folder_id, clean_line(name, "a folder name", LONGEST_NAME))

    def move(self, user_id: str, folder_id: str, parent_id: str | None) -> None:
        """Move a folder to the top, or inside another one the person can edit."""
        self._policy.require_folder(user_id, folder_id, Role.OWNER)
        if parent_id is not None:
            self._policy.require_folder(user_id, parent_id, Role.EDITOR)
        with self._db.transaction():
            self._tree.move(folder_id, parent_id)
            self._recorder.folder(EventKind.MOVED, self._folders.get(folder_id), user_id)

    def delete(self, user_id: str, folder_id: str) -> None:
        """Delete a folder once nothing is left in it.

        What is left can be a document the person cannot open, which its own owner has to move.
        """
        self._policy.require_folder(user_id, folder_id, Role.OWNER)
        if not self._folders.is_empty(folder_id):
            raise Invalid("the folder still holds something, which may be hidden from you")
        with self._db.transaction():
            self._grants.clear_item(folder_id)
            self._tree.delete(folder_id)
