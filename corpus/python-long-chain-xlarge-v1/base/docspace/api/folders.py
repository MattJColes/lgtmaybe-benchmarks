"""Handlers for folders."""

from __future__ import annotations

from docspace.clock import Clock
from docspace.documents.store import DocumentStore
from docspace.errors import Invalid, NotFound
from docspace.folders.store import Folder, FolderStore


class FolderApi:
    def __init__(self, clock: Clock, folders: FolderStore, documents: DocumentStore) -> None:
        self._clock = clock
        self._folders = folders
        self._documents = documents

    def create(self, user_id: str, name: str, parent_id: str | None = None) -> dict[str, object]:
        if parent_id is not None:
            self._own(user_id, parent_id)
        cleaned = name.strip()
        if not 1 <= len(cleaned) <= 100:
            raise Invalid("a folder name needs 1 to 100 characters")
        folder = self._folders.add(cleaned, user_id, parent_id, self._clock.now())
        return {"id": folder.id, "name": folder.name}

    def open(self, user_id: str, folder_id: str) -> dict[str, object]:
        folder = self._own(user_id, folder_id)
        return {
            "id": folder.id,
            "name": folder.name,
            "folders": [
                {"id": child.id, "name": child.name} for child in self._folders.children(folder.id)
            ],
            "documents": [
                {"id": document.id, "title": document.title}
                for document in self._documents.in_folder(folder.id)
            ],
        }

    def _own(self, user_id: str, folder_id: str) -> Folder:
        folder = self._folders.get(folder_id)
        if folder.owner_id != user_id:
            raise NotFound("no such folder")
        return folder
