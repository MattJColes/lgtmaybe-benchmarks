"""Handlers for sharing folders and documents."""

from __future__ import annotations

from docspace.access.grants import Grant, GrantStore, HolderKind
from docspace.access.groups import GroupStore
from docspace.access.links import LinkService
from docspace.access.policy import AccessPolicy
from docspace.access.roles import Role
from docspace.activity.events import EventKind
from docspace.activity.recorder import Recorder
from docspace.api.fields import shared_role
from docspace.config import parse_span
from docspace.documents.store import Document, DocumentStore
from docspace.documents.versions import VersionStore
from docspace.errors import Invalid, NotFound
from docspace.folders.store import FolderStore
from docspace.notifications import NoticeKind, Notifier
from docspace.storage.database import Database
from docspace.users import UserStore


class SharingApi:
    def __init__(
        self,
        db: Database,
        users: UserStore,
        groups: GroupStore,
        folders: FolderStore,
        documents: DocumentStore,
        grants: GrantStore,
        policy: AccessPolicy,
        recorder: Recorder,
        notifier: Notifier,
    ) -> None:
        self._db = db
        self._users = users
        self._groups = groups
        self._folders = folders
        self._documents = documents
        self._grants = grants
        self._policy = policy
        self._recorder = recorder
        self._notifier = notifier

    def share(
        self, user_id: str, document_id: str, holder_id: str, role: str, kind: str = "user"
    ) -> None:
        """Share a document with a person or a group, and let them know."""
        document = self._own(user_id, document_id)
        grant = self._grant(document.id, holder_id, role, kind)
        with self._db.transaction():
            self._grants.give(grant)
            self._recorder.document(EventKind.SHARED, document, user_id)
            self._notifier.tell(self._grants.people(grant), NoticeKind.SHARED, document, user_id)

    def share_folder(
        self, user_id: str, folder_id: str, holder_id: str, role: str, kind: str = "user"
    ) -> None:
        """Share a folder, along with whatever takes its access from it."""
        self._policy.require_folder(user_id, folder_id, Role.OWNER)
        grant = self._grant(folder_id, holder_id, role, kind)
        with self._db.transaction():
            self._grants.give(grant)
            self._recorder.folder(EventKind.SHARED, self._folders.get(folder_id), user_id)

    def unshare(self, user_id: str, document_id: str, holder_id: str) -> None:
        self._own(user_id, document_id)
        if not self._grants.revoke(document_id, holder_id):
            raise NotFound("the document is not shared with them")

    def unshare_folder(self, user_id: str, folder_id: str, holder_id: str) -> None:
        """Take back a share on this folder. One on a folder above it still applies."""
        self._policy.require_folder(user_id, folder_id, Role.OWNER)
        if not self._grants.revoke(folder_id, holder_id):
            raise NotFound("the folder is not shared with them")

    def shares(self, user_id: str, document_id: str) -> list[dict[str, str]]:
        self._own(user_id, document_id)
        return self._shares_on(document_id)

    def folder_shares(self, user_id: str, folder_id: str) -> list[dict[str, str]]:
        self._policy.require_folder(user_id, folder_id, Role.OWNER)
        return self._shares_on(folder_id)

    def shared_with_me(self, user_id: str) -> dict[str, list[dict[str, str]]]:
        """The items shared with the person or their groups, without what lies below them."""
        held = self._grants.held_by(self._policy.holders(user_id))
        folders = [f for f in self._folders.many(held).values() if f.owner_id != user_id]
        documents = [d for d in self._documents.many(held) if d.owner_id != user_id]
        return {
            "folders": [
                {"id": folder.id, "name": folder.name}
                for folder in sorted(folders, key=lambda folder: (folder.name, folder.id))
            ],
            "documents": [{"id": document.id, "title": document.title} for document in documents],
        }

    def _shares_on(self, item_id: str) -> list[dict[str, str]]:
        grants = self._grants.on_item(item_id)
        holders = [grant.holder_id for grant in grants]
        names = {
            **{user.id: user.name for user in self._users.many(holders).values()},
            **{group.id: group.name for group in self._groups.many(holders).values()},
        }
        return [
            {
                "id": grant.holder_id,
                "kind": grant.kind.value,
                "name": names[grant.holder_id],
                "role": grant.role.name.lower(),
            }
            for grant in grants
        ]

    def _grant(self, item_id: str, holder_id: str, role: str, kind: str) -> Grant:
        """Check a request to share. Any group can be named, as any person can."""
        if kind == HolderKind.GROUP:
            holder_id = self._groups.get(holder_id).id
        elif kind == HolderKind.USER:
            holder_id = self._users.get(holder_id).id
        else:
            raise Invalid("share with a user or a group")
        return Grant(item_id, holder_id, HolderKind(kind), shared_role(role))

    def _own(self, user_id: str, document_id: str) -> Document:
        document = self._documents.get(document_id)
        self._policy.require(user_id, document, Role.OWNER)
        return document


class LinkApi:
    """Links are made and taken back by the document's owner, and opened by anyone."""

    def __init__(
        self,
        documents: DocumentStore,
        versions: VersionStore,
        links: LinkService,
        policy: AccessPolicy,
    ) -> None:
        self._documents = documents
        self._versions = versions
        self._links = links
        self._policy = policy

    def create(self, user_id: str, document_id: str, lasts: str | None = None) -> dict[str, object]:
        """Make a link, for a span such as "12h" if the owner wants less than the usual time."""
        self._own(user_id, document_id)
        try:
            span = None if lasts is None else parse_span(lasts)
        except ValueError as error:
            raise Invalid(str(error)) from error
        link = self._links.create(document_id, user_id, span)
        return {"token": link.token, "expires_at": link.expires_at}

    def for_document(self, user_id: str, document_id: str) -> list[dict[str, object]]:
        self._own(user_id, document_id)
        return [
            {"id": link.id, "expires_at": link.expires_at, "opened": link.opened}
            for link in self._links.for_document(document_id)
        ]

    def revoke(self, user_id: str, document_id: str, link_id: str) -> None:
        self._own(user_id, document_id)
        if not self._links.revoke(document_id, link_id):
            raise NotFound("no such link")

    def open(self, token: str) -> dict[str, str]:
        """The document as it is now, for whoever has the link."""
        document = self._documents.get(self._links.follow(token))
        body = self._versions.body(document.id, document.version)
        return {"title": document.title, "body": body}

    def _own(self, user_id: str, document_id: str) -> None:
        self._policy.require(user_id, self._documents.get(document_id), Role.OWNER)
