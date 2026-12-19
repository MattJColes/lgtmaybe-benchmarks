"""Decides what a person may do."""

from __future__ import annotations

from docspace.access.grants import GrantStore
from docspace.access.roles import Role
from docspace.documents.store import Document
from docspace.errors import NotAllowed, NotFound


class AccessPolicy:
    def __init__(self, grants: GrantStore) -> None:
        self._grants = grants

    def document_role(self, user_id: str, document: Document) -> Role | None:
        if document.owner_id == user_id:
            return Role.OWNER
        return self._grants.role(user_id, document.id)

    def require(self, user_id: str, document: Document, needed: Role) -> None:
        """Raise unless the user has the role; without any role the document stays hidden."""
        role = self.document_role(user_id, document)
        if role is None:
            raise NotFound("no such document")
        if role < needed:
            raise NotAllowed(f"this needs the {needed.name.lower()} role")
