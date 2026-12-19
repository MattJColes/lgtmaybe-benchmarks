"""Handlers for sharing documents."""

from __future__ import annotations

from docspace.access.grants import Grant, GrantStore
from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.documents.store import DocumentStore
from docspace.errors import Invalid, NotFound
from docspace.users import UserStore


class SharingApi:
    def __init__(
        self,
        users: UserStore,
        documents: DocumentStore,
        grants: GrantStore,
        policy: AccessPolicy,
    ) -> None:
        self._users = users
        self._documents = documents
        self._grants = grants
        self._policy = policy

    def share(self, user_id: str, document_id: str, person_id: str, role: str) -> None:
        self._own(user_id, document_id)
        self._grants.give(Grant(document_id, self._users.get(person_id).id, _shared_role(role)))

    def unshare(self, user_id: str, document_id: str, person_id: str) -> None:
        self._own(user_id, document_id)
        if not self._grants.revoke(document_id, person_id):
            raise NotFound("the document is not shared with them")

    def shares(self, user_id: str, document_id: str) -> list[dict[str, str]]:
        self._own(user_id, document_id)
        grants = self._grants.on_item(document_id)
        people = self._users.many(grant.user_id for grant in grants)
        return [
            {"name": people[grant.user_id].name, "role": grant.role.name.lower()}
            for grant in grants
        ]

    def _own(self, user_id: str, document_id: str) -> None:
        self._policy.require(user_id, self._documents.get(document_id), Role.OWNER)


def _shared_role(name: str) -> Role:
    roles = {"reader": Role.READER, "editor": Role.EDITOR}
    if name not in roles:
        raise Invalid("share as a reader or an editor")
    return roles[name]
