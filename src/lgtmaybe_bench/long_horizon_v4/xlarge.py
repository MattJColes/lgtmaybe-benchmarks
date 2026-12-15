"""About 4,800 changed lines: folder sharing, search, history and more for shared documents."""

from __future__ import annotations

from lgtmaybe_bench.long_horizon_v4.authoring import AuthoredCase, Bug, Decoy

_SETUP = """
from docspace.app import build
from docspace.clock import Clock
from docspace.config import Settings
from docspace.errors import DocspaceError, EditConflict, Invalid, NotFound

DAY = 86_400_000

class FakeClock(Clock):
    time = 1_700_000_000_000
    def now(self):
        return self.time

class Outbox:
    def __init__(self):
        self.sent = []
    def send(self, to, subject, text):
        self.sent.append(text)

clock, outbox = FakeClock(), Outbox()
app = build(Settings(database=":memory:"), clock, outbox)
ana = app.users.add("Ana", "ana@example.com", admin=True).id
ben = app.users.add("Ben", "ben@example.com").id
plans = app.folders.create(ana, "Plans")["id"]

def write(title="Roadmap", body="one", folder=plans):
    return app.documents.create(ana, folder, title, body)["id"]
"""

CASE = AuthoredCase(
    name="python-long-chain-xlarge-v1",
    commit_message=(
        "Share folders with people and groups, and add full-text search, version history with "
        "retention rules and legal holds, storage limits, drafts, comments, links, an activity "
        "feed, an inbox and digests"
    ),
    bugs=(
        Bug(
            label="link-lifetime-seconds-added-to-milliseconds",
            lens="correctness",
            keywords=(
                "millisecond",
                "seconds",
                "unit mismatch",
                "mixed unit",
                "mixes unit",
                "wrong unit",
                "1000x",
                "1,000 times",
                "1000 times",
                "10 minutes",
                "ten minutes",
            ),
            places=(
                "docspace/access/links.py::LinkService.create",
                "docspace/config.py::parse_span",
                "docspace/clock.py::Clock",
            ),
            also_reported_at=(
                "docspace/api/sharing.py::LinkApi.create",
                "docspace/config.py::Settings",
            ),
            demo="""
from docspace.app import build
from docspace.clock import Clock
from docspace.config import Settings

app = build(Settings(database=":memory:"), Clock(), None)
ana = app.users.add("Ana", "ana@example.com").id
folder = app.folders.create(ana, "Plans")["id"]
document = app.documents.create(ana, folder, "Roadmap", "one")["id"]
link = app.links.create(ana, document, "7d")
# Seven days should be 604,800,000 ms. The link ends after about ten minutes.
print("BUG" if link["expires_at"] - Clock().now() < 3_600_000 else "OK")
""",
        ),
        Bug(
            label="group-joiner-keeps-the-cached-refusal",
            lens="correctness",
            keywords=(
                "stale",
                "newly added",
                "new member",
                "added member",
                "added user",
                "added people",
                "added person",
                "joins",
                "joiner",
                "still denied",
                "still refused",
                "locked out",
                "remains denied",
                "cached denial",
                "cached none",
                "cached refusal",
                "negative answer",
                "negative cache",
                "negative result",
                "never drop",
                "not dropped",
                "not evicted",
                "not cleared",
                "join later",
                "who join",
                "not invalidat",
                "never invalidat",
                "without invalidat",
                "isn't invalidat",
                "n't invalidate",
                "fails to invalidate",
                "misses invalidat",
            ),
            places=(
                "docspace/access/groups.py::GroupStore.update_members",
                "docspace/access/cache.py::DecisionCache.drop",
                "docspace/access/policy.py::AccessPolicy.folder_role",
            ),
            also_reported_at=(
                "docspace/access/cache.py::DecisionCache.recall",
                "docspace/access/cache.py::DecisionCache.remember",
            ),
            demo=_SETUP
            + """
group = app.groups.create(ana, "Design")["id"]
app.sharing.share_folder(ana, plans, group, "reader", "group")
try:
    app.folders.open(ben, plans)
    print("BROKEN")
except NotFound:
    pass
app.groups.change_members(ana, group, add=[ben])
try:
    app.folders.open(ben, plans)
    print("OK")
except NotFound:
    print("BUG")
""",
        ),
        Bug(
            label="sweep-deletes-restored-current-version",
            lens="correctness",
            keywords=(
                "restored",
                "restoring",
                "after a restore",
                "deletes the current",
                "highest number",
                "live version",
                "restores",
                " restore ",
            ),
            places=(
                "docspace/documents/versions.py::VersionStore.newest_of_each",
                "docspace/documents/history.py::HistoryService.restore",
                "docspace/documents/retention.py::Sweeper.run",
            ),
            demo=_SETUP
            + """
document = write()
clock.time += 400 * DAY
app.documents.save(ana, document, "two", 1)
app.history.restore(ana, document, 1, 2)
app.jobs.run_due()
try:
    app.documents.open(ana, document)
    print("OK")
except NotFound:
    print("BUG")
""",
        ),
        Bug(
            label="digest-names-highest-version-not-latest-event",
            lens="correctness",
            keywords=(
                "chronolog",
                "time order",
                "by time",
                "not the latest",
                "not the most recent",
                "not the last",
                "not necessarily the latest",
                "not necessarily the most recent",
                "most recent event",
                "latest event",
                "last event",
                "older version",
                "earlier version",
                "sorted by version",
                "sorts by version",
                "sort by version",
                "events[-1]",
                "events by version",
                "ordered by version",
                "order by version",
                "by version number",
                "by the version",
            ),
            places=(
                "docspace/activity/grouping.py::by_document",
                "docspace/activity/digest.py::headline",
                "docspace/activity/recorder.py::Recorder.comment",
            ),
            also_reported_at=("docspace/activity/digest.py::DigestService.lines",),
            demo=_SETUP
            + """
document = write()
app.sharing.share(ana, document, ben, "editor")
clock.time += 1_000
app.documents.save(ben, document, "two", 1)
clock.time += 3_600_000
app.comments.add(ben, document, 1, "The first version was better")
clock.time += DAY
app.jobs.run_due()
[text] = outbox.sent
print("BUG" if "last edited by Ben" in text else "OK")
""",
        ),
        Bug(
            label="autosave-hides-the-edit-conflict",
            lens="correctness",
            keywords=(
                "lost update",
                "overwrit",
                "conflict check",
                "conflict detection",
                "conflict is never",
                "without a conflict",
                "no conflict",
                "bypass",
                "defeat",
                "clobber",
                "silently replac",
                "base version",
                "saved_at",
                "optimistic",
                "someone else",
                "somebody else",
                "concurrent edit",
                "concurrent change",
                "intervening",
            ),
            places=(
                "docspace/documents/drafts.py::DraftStore.write",
                "docspace/api/documents.py::DocumentApi.publish",
                "docspace/documents/versions.py::VersionStore.number_at",
            ),
            demo=_SETUP
            + """
document = write()
app.sharing.share(ana, document, ben, "editor")
app.documents.autosave(ben, document, "one, with Ben's change")
clock.time += 1_000
app.documents.save(ana, document, "one, with Ana's change", 1)
clock.time += 1_000
app.documents.autosave(ben, document, "one, with Ben's changes")
try:
    app.documents.publish(ben, document)
    print("BUG" if "Ana" not in app.documents.open(ana, document)["body"] else "OK")
except EditConflict:
    print("OK")
""",
        ),
        Bug(
            label="shared-text-charged-per-version-credited-once",
            lens="correctness",
            keywords=(
                "drift",
                "storage usage",
                "recorded usage",
                "usage total",
                "usage counter",
                "usage grows",
                "usage never",
                "usage stays",
                "inflat",
                "overcount",
                "over-count",
                "undercredit",
                "under-credit",
                "never credited",
                "never refunded",
                "credited only",
                "credits only",
                "asymmetr",
                "overcharg",
                "over-charg",
                "charged twice",
                "charged for every",
                "charged on every",
                "dedup",
                "credit",
                "per version",
                "refund",
                "charges every version",
                "charges each version",
                "give back",
                "gives back",
            ),
            places=(
                "docspace/documents/versions.py::VersionStore.delete",
                "docspace/documents/versions.py::VersionStore.add",
                "docspace/storage/blobs.py::BlobStore.put",
                "docspace/storage/blobs.py::BlobStore.release",
            ),
            demo=_SETUP
            + """
document = write(body="x" * 1_000)
app.documents.copy(ana, document, plans)
for item in app.folders.open(ana, plans)["documents"]:
    app.documents.delete(ana, item["id"])
# Nothing is stored any more, so nothing should be counted.
print("BUG" if app.admin.my_storage(ana)["used"] == 1_000 else "OK")
""",
        ),
        Bug(
            label="feed-reveals-restricted-titles-after-deletion",
            lens="security",
            keywords=(
                "restricted",
                "deleted document",
                "deleted doc",
                "after deletion",
                "after it is deleted",
                "leak",
                "disclos",
                "expose",
                "reveal",
                "gone document",
                "was restricted",
            ),
            places=(
                "docspace/activity/feed.py::ActivityFeed.page",
                "docspace/activity/recorder.py::Recorder.document",
                "docspace/access/policy.py::AccessPolicy.readable",
            ),
            demo=_SETUP
            + """
document = write("Layoffs in May")
app.documents.restrict(ana, document, True)
app.sharing.share_folder(ana, plans, ben, "reader")
before = str(app.activity.feed(ben))
app.documents.delete(ana, document)
after = str(app.activity.feed(ben))
if "Layoffs" in before:
    print("BROKEN")
else:
    print("BUG" if "Layoffs in May" in after else "OK")
""",
        ),
        Bug(
            label="search-looks-up-every-ancestor-of-every-hit",
            lens="performance",
            keywords=(
                "n+1",
                "per hit",
                "per result",
                "each hit",
                "every hit",
                "for every result",
                "for each result",
                "per level",
                "each level",
                "every level",
                "per ancestor",
                "each ancestor",
                "every ancestor",
                "one query per",
                "query per",
                "queries per",
                "round trip",
                "round-trip",
                "per-hit",
                "for each folder",
                "per folder",
                "o(",
                "each candidate",
                "lineage",
            ),
            places=(
                "docspace/search/visibility.py::ReaderView.sees",
                "docspace/search/service.py::SearchService.search",
                "docspace/folders/tree.py::FolderTree.climb",
                "docspace/folders/store.py::FolderStore.many",
            ),
            demo=_SETUP
            + """
from docspace.storage.database import Database

app.sharing.share_folder(ana, plans, ben, "reader")
folder = plans
for level in range(9):
    folder = app.folders.create(ana, f"Level {level}", folder)["id"]
for number in range(20):
    write(f"Plan {number}", folder=folder)
app.jobs.run_due()

queries = []
run_query = Database.all

def counted(self, sql, *values):
    queries.append(sql)
    return run_query(self, sql, *values)

Database.all = counted
found = app.search.search(ben, "plan")
print("BUG" if len(found) == 20 and len(queries) >= 180 else "OK")
""",
        ),
    ),
    decoys=(
        Decoy(
            label="moving-a-document-needs-no-cache-change",
            place="docspace/documents/editing.py::Editor.move",
            demo=_SETUP
            + """
shared = app.folders.create(ana, "Shared")["id"]
app.sharing.share_folder(ana, shared, ben, "reader")
document = write(folder=shared)
app.documents.open(ben, document)
app.documents.move(ana, document, plans)
try:
    app.documents.open(ben, document)
    print("BROKEN")
except NotFound:
    print("OK")
""",
        ),
        Decoy(
            label="quota-is-checked-after-the-write-but-undone",
            place="docspace/storage/quota.py::StorageUsage.charge",
            demo=_SETUP
            + """
document = write(body="x" * 10)
app.admin.set_storage_limit(ana, ana, 15)
try:
    app.documents.save(ana, document, "y" * 10, 1)
    print("BROKEN")
except DocspaceError:
    used = app.admin.my_storage(ana)["used"]
    version = app.documents.open(ana, document)["version"]
    stored = app.admin.storage(ana)["stored_bytes"]
    print("OK" if (used, version, stored) == (10, 1, 10) else "BROKEN")
""",
        ),
        Decoy(
            label="search-terms-are-bound-not-formatted",
            place="docspace/search/index.py::SearchIndex.find",
            demo=_SETUP
            + """
write("Plan", "robert drop table")
app.jobs.run_due()
hits = app.search.search(ana, "Robert'); DROP TABLE documents; --") == []
found = app.search.search(ana, "robert') drop table --")
print("OK" if hits and len(found) == 1 else "BROKEN")
""",
        ),
        Decoy(
            label="digest-window-has-no-gap-or-overlap",
            place="docspace/activity/events.py::EventLog.for_watcher",
            demo=_SETUP
            + """
document = write()
app.sharing.share(ana, document, ben, "editor")
clock.time += DAY
app.jobs.run_due()
app.documents.save(ben, document, "two", 1)  # in the same millisecond as the digest
clock.time += DAY
app.jobs.run_due()
clock.time += DAY
app.jobs.run_due()
print("OK" if [text.split(", ")[0] for text in outbox.sent] == ["Roadmap: 1 update"] else "BROKEN")
""",
        ),
        Decoy(
            label="folder-cannot-move-into-itself",
            place="docspace/folders/tree.py::FolderTree.move",
            demo=_SETUP
            + """
inner = app.folders.create(ana, "Inner", plans)["id"]
refused = 0
for target in (plans, inner):
    try:
        app.folders.move(ana, plans, target)
    except Invalid:
        refused += 1
print("OK" if refused == 2 else "BROKEN")
""",
        ),
        Decoy(
            label="snippet-position-survives-case-folding",
            place="docspace/search/service.py::snippet",
            demo="""
from docspace.search.service import snippet

print("OK" if "launch" in snippet("\\u00df" * 300 + " launch", {"launch"}) else "BROKEN")
""",
        ),
        Decoy(
            label="notices-are-filtered-when-read-not-when-written",
            place="docspace/notifications.py::Notifier.tell",
            demo=_SETUP
            + """
document = write()
app.sharing.share(ana, document, ben, "reader")
app.comments.watch(ben, document)
app.sharing.unshare(ana, document, ben)
app.documents.rename(ana, document, "Secret")
app.documents.save(ana, document, "two", 1)
print("OK" if app.activity.inbox(ben) == [] else "BROKEN")
""",
        ),
    ),
)
