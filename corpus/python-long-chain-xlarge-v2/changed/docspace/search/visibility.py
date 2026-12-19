"""Decides which search hits a person gets to see."""

from __future__ import annotations

from docspace.access.grants import GrantStore
from docspace.access.policy import AccessPolicy
from docspace.folders.store import FolderStore
from docspace.folders.tree import FolderTree
from docspace.search.index import Hit


class ReaderView:
    """What one person can open, by the same rules as AccessPolicy.document_role."""

    def __init__(self, user_id: str, opened: frozenset[str], tree: FolderTree) -> None:
        self._user_id = user_id
        self._opened = opened
        self._tree = tree

    def sees(self, hit: Hit) -> bool:
        if hit.owner_id == self._user_id or hit.document_id in self._opened:
            return True
        if hit.restricted:
            return False
        return any(folder.id in self._opened for folder in self._tree.climb(hit.folder_id))


class Visibility:
    def __init__(
        self, policy: AccessPolicy, grants: GrantStore, folders: FolderStore, tree: FolderTree
    ) -> None:
        self._policy = policy
        self._grants = grants
        self._folders = folders
        self._tree = tree

    def for_reader(self, user_id: str) -> ReaderView:
        """Look up everything shared with the person and every folder they own."""
        shared = self._grants.held_by(self._policy.holders(user_id))
        return ReaderView(user_id, shared | self._folders.owned_by(user_id), self._tree)
