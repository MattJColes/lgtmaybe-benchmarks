"""Puts the service together."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.access.grants import GrantStore
from docspace.access.policy import AccessPolicy
from docspace.api.documents import DocumentApi
from docspace.api.folders import FolderApi
from docspace.api.people import PeopleApi
from docspace.api.search import SearchApi
from docspace.api.sharing import SharingApi
from docspace.clock import Clock
from docspace.config import Settings
from docspace.documents.store import DocumentStore
from docspace.documents.versions import VersionStore
from docspace.folders.store import FolderStore
from docspace.search.service import SearchService
from docspace.storage.blobs import BlobStore
from docspace.storage.database import Database
from docspace.users import UserStore


@dataclass(frozen=True, slots=True)
class App:
    users: UserStore
    people: PeopleApi
    folders: FolderApi
    documents: DocumentApi
    sharing: SharingApi
    search: SearchApi


def build(settings: Settings, clock: Clock) -> App:
    """Build the service. One process serves a workspace, one request at a time."""
    db = Database(settings.database)
    users = UserStore(db)
    folders = FolderStore(db)
    documents = DocumentStore(db)
    versions = VersionStore(db, BlobStore(db))
    grants = GrantStore(db)
    policy = AccessPolicy(grants)
    return App(
        users=users,
        people=PeopleApi(users),
        folders=FolderApi(clock, folders, documents),
        documents=DocumentApi(
            db, clock, folders, documents, versions, grants, policy, settings.max_body
        ),
        sharing=SharingApi(users, documents, grants, policy),
        search=SearchApi(SearchService(db)),
    )
