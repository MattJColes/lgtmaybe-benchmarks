"""Puts the service together."""

from __future__ import annotations

from dataclasses import dataclass

from docspace.access.cache import DecisionCache
from docspace.access.changes import AccessChanges
from docspace.access.grants import GrantStore
from docspace.access.groups import GroupStore
from docspace.access.links import LinkService
from docspace.access.policy import AccessPolicy
from docspace.activity.digest import DigestService, Mailer
from docspace.activity.events import EventLog
from docspace.activity.feed import ActivityFeed
from docspace.activity.recorder import Recorder
from docspace.api.activity import ActivityApi
from docspace.api.admin import AdminApi
from docspace.api.comments import CommentApi
from docspace.api.documents import DocumentApi
from docspace.api.folders import FolderApi
from docspace.api.groups import GroupApi
from docspace.api.history import HistoryApi
from docspace.api.people import PeopleApi
from docspace.api.search import SearchApi
from docspace.api.sharing import LinkApi, SharingApi
from docspace.clock import Clock
from docspace.config import Settings
from docspace.documents.comments import CommentStore
from docspace.documents.drafts import DraftStore
from docspace.documents.editing import Editor
from docspace.documents.history import HistoryService
from docspace.documents.holds import HoldStore
from docspace.documents.retention import RetentionRules, Sweeper
from docspace.documents.store import DocumentStore
from docspace.documents.versions import VersionStore
from docspace.folders.store import FolderStore
from docspace.folders.tree import FolderTree
from docspace.jobs import DAY, HOUR, MINUTE, Job, JobRunner
from docspace.notifications import Inbox, Notifier, PreferenceStore
from docspace.search.index import SearchIndex
from docspace.search.service import SearchService
from docspace.search.visibility import Visibility
from docspace.storage.blobs import BlobStore
from docspace.storage.database import Database
from docspace.storage.quota import StorageUsage
from docspace.users import UserStore

EVENTS_KEPT = 180 * DAY
READ_NOTICES_KEPT = 30 * DAY


@dataclass(frozen=True, slots=True)
class App:
    users: UserStore
    people: PeopleApi
    groups: GroupApi
    folders: FolderApi
    documents: DocumentApi
    history: HistoryApi
    comments: CommentApi
    sharing: SharingApi
    links: LinkApi
    search: SearchApi
    activity: ActivityApi
    admin: AdminApi
    jobs: JobRunner


def build(settings: Settings, clock: Clock, mailer: Mailer) -> App:
    """Build the service. One process serves a workspace, one request or job at a time."""
    db = Database(settings.database)
    users = UserStore(db)
    changes = AccessChanges()
    groups = GroupStore(db, changes)
    grants = GrantStore(db, groups, changes)
    folders = FolderStore(db)
    tree = FolderTree(db, folders, changes)
    policy = AccessPolicy(tree, groups, grants, DecisionCache(changes))

    blobs = BlobStore(db)
    usage = StorageUsage(db, settings.quota_bytes)
    documents = DocumentStore(db)
    versions = VersionStore(db, blobs, usage)
    comments = CommentStore(db, clock)
    links = LinkService(db, clock, settings.link_lifetime)
    holds = HoldStore(db, clock)
    rules = RetentionRules(db, tree, settings.keep_days)

    log = EventLog(db)
    recorder = Recorder(log, clock)
    notifier = Notifier(db, clock)
    inbox = Inbox(db, clock, documents, policy)
    digests = DigestService(db, clock, users, documents, log, policy, mailer)

    index = SearchIndex(db, documents, versions)
    search = SearchService(index, versions, Visibility(policy, grants, folders, tree), tree)
    editor = Editor(db, clock, documents, versions, grants, holds, index, recorder, notifier)
    sweeper = Sweeper(clock, versions, holds, rules)

    jobs = [
        Job("index", MINUTE, index.catch_up),
        Job("digests", HOUR, digests.send_due),
        Job("sweep", DAY, sweeper.run),
        Job("links", DAY, links.forget_expired),
        Job("events", DAY, lambda: log.forget_before(clock.ago(EVENTS_KEPT))),
        Job("notices", DAY, lambda: inbox.forget_read_before(clock.ago(READ_NOTICES_KEPT))),
    ]
    return App(
        users=users,
        people=PeopleApi(users),
        groups=GroupApi(users, groups),
        folders=FolderApi(db, clock, folders, tree, documents, grants, policy, recorder),
        documents=DocumentApi(
            db, documents, versions, DraftStore(db, clock), editor, policy, settings.max_body
        ),
        history=HistoryApi(users, documents, HistoryService(versions, editor), policy),
        comments=CommentApi(db, users, documents, comments, recorder, notifier, policy),
        sharing=SharingApi(
            db, users, groups, folders, documents, grants, policy, recorder, notifier
        ),
        links=LinkApi(documents, versions, links, policy),
        search=SearchApi(search, policy),
        activity=ActivityApi(
            users,
            documents,
            ActivityFeed(log, documents, policy),
            inbox,
            PreferenceStore(db, clock),
            policy,
        ),
        admin=AdminApi(users, folders, documents, blobs, usage, holds, rules),
        jobs=JobRunner(db, clock, jobs),
    )
