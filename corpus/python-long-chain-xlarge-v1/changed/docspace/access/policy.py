"""Decides what a person may do."""

from __future__ import annotations

from collections.abc import Iterable

from docspace.access.cache import DecisionCache
from docspace.access.grants import GrantStore
from docspace.access.groups import GroupStore
from docspace.access.roles import Role
from docspace.documents.store import Document
from docspace.errors import NotAllowed, NotFound
from docspace.folders.tree import FolderTree


class AccessPolicy:
    """Roles come from ownership, from a share with the person, or from one with their group."""

    def __init__(
        self, tree: FolderTree, groups: GroupStore, grants: GrantStore, cache: DecisionCache
    ) -> None:
        self._tree = tree
        self._groups = groups
        self._grants = grants
        self._cache = cache

    def holders(self, user_id: str) -> list[str]:
        """The ids a share can name to reach this person."""
        return [user_id, *(group.id for group in self._groups.joined_by(user_id))]

    def folder_role(self, user_id: str, folder_id: str) -> Role | None:
        """The person's role in a folder, or None without one or if the folder is gone.

        Owning a folder, or a share on it, counts for everything below it.
        """
        known = self._cache.recall(user_id, folder_id)
        if known is not None:
            return known.role
        holders = self.holders(user_id)
        lineage = self._tree.lineage(folder_id)
        if any(folder.owner_id == user_id for folder in lineage):
            role: Role | None = Role.OWNER
        else:
            role = self._grants.best(holders, [folder.id for folder in lineage])
        self._cache.remember(user_id, folder_id, role, holders)
        return role

    def is_open_to(self, user_id: str, folder_id: str) -> bool:
        return self.folder_role(user_id, folder_id) is not None

    def document_role(self, user_id: str, document: Document) -> Role | None:
        if document.owner_id == user_id:
            return Role.OWNER
        own = self._grants.best(self.holders(user_id), [document.id])
        if document.restricted:
            return own
        inherited = self.folder_role(user_id, document.folder_id)
        return max((role for role in (own, inherited) if role is not None), default=None)

    def readable(self, user_id: str, documents: Iterable[Document]) -> list[Document]:
        """The documents the person may open, in the order given.

        The same rules as document_role, with one look at the shares for the whole list.
        """
        held = self._grants.held_by(self.holders(user_id))
        return [
            document
            for document in documents
            if document.owner_id == user_id
            or document.id in held
            or (not document.restricted and self.is_open_to(user_id, document.folder_id))
        ]

    def require(self, user_id: str, document: Document, needed: Role) -> None:
        """Raise unless the person has the role; without any role the document stays hidden."""
        _check(self.document_role(user_id, document), needed, "document")

    def require_folder(self, user_id: str, folder_id: str, needed: Role) -> None:
        _check(self.folder_role(user_id, folder_id), needed, "folder")


def _check(role: Role | None, needed: Role, what: str) -> None:
    if role is None:
        raise NotFound(f"no such {what}")
    if role < needed:
        raise NotAllowed(f"this needs the {needed.name.lower()} role")
