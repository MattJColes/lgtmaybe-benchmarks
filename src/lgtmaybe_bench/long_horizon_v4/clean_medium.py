"""About 1,500 changed lines without a bug: webhooks added to an event service."""

from __future__ import annotations

from lgtmaybe_bench.long_horizon_v4.authoring import AuthoredCase, Decoy

_SETUP = """
import tempfile
from pathlib import Path
from eventbox.api import EventApi
from eventbox.db import Database
from eventbox.dead_letters import DeadLetters
from eventbox.deliveries import LEASE_MS, Deliveries
from eventbox.errors import NotAllowed, NotFound
from eventbox.events import EventStore
from eventbox.publishing import Publisher
from eventbox.receiver import verify
from eventbox.reports import Reports
from eventbox.retry import MAX_ATTEMPTS
from eventbox.routing import Router
from eventbox.signing import Signer
from eventbox.subscriptions import Subscriptions
from eventbox.transport import Outcome, Sender
from eventbox.webhooks_api import WebhookApi
from eventbox.worker import Worker
from eventbox.workspaces import Role, Workspaces

DAY = 86_400_000
folder = tempfile.TemporaryDirectory()
time = [1_772_323_200_000]  # 2026-03-01
clock = lambda: time[0]
db = Database(Path(folder.name) / "events.db")
members, store, signer = Workspaces(db), EventStore(db), Signer(bytes(32))
members.add_member("acme", "ana", Role.ADMIN)
members.add_member("acme", "max", Role.MEMBER)
members.add_member("other", "olu", Role.ADMIN)
events = EventApi(members, store, Publisher(db, store, Router(), clock))
hooks = WebhookApi(
    members, Subscriptions(db, clock), DeadLetters(db, members, clock), Reports(db, clock), signer
)
queue = Deliveries(db, clock)
sent, planned = [], []

class Recorder:
    def post(self, url, body, headers):
        sent.append((body, headers))
        return planned.pop(0) if planned else Outcome(status=200)

worker = Worker(queue, Recorder(), signer, clock)

def add(*types, url="https://hooks.example.com/in"):
    return hooks.create_webhook("ana", "acme", url, list(types) or ["*"])

def publish(key, type="order.created"):
    return events.publish("ana", "acme", key, type, {})

def drain():
    while worker.run_once():
        pass

def dead():
    return hooks.list_dead_letters("ana", "acme")["dead_letters"]

def report(first="2026-03-01", last="2026-03-01"):
    return hooks.webhook_report("max", "acme", first, last)
"""

CASE = AuthoredCase(
    name="python-long-chain-clean-medium-v1",
    commit_message=(
        "Send events to webhooks: subscriptions, signed requests, retries with backoff, "
        "a dead-letter list with replay, and a delivery report"
    ),
    clean_trap=(
        "Units, cache invalidation, access checks, address checks and inclusive dates look "
        "wrong where they are used but are handled correctly in another file."
    ),
    bugs=(),
    decoys=(
        Decoy(
            label="backoff-seconds-stored-as-milliseconds",
            place="eventbox/worker.py::Worker._settle",
            demo=_SETUP
            + """
add()
publish("k")
planned.append(Outcome(status=500))
drain()
time[0] += 29_000
early = worker.run_once()
time[0] += 8_000
print("OK" if not early and worker.run_once() else "BROKEN")
""",
        ),
        Decoy(
            label="route-cache-follows-trigger-revisions",
            place="eventbox/routing.py::Router.matching",
            demo=_SETUP
            + """
counts = []
def reached(key):
    sent.clear()
    publish(key)
    drain()
    counts.append(len(sent))
reached("none")
hook = add()["id"]
reached("added")
hooks.pause_webhook("ana", "acme", hook)
reached("paused")
hooks.resume_webhook("ana", "acme", hook)
reached("resumed")
hooks.delete_webhook("ana", "acme", hook)
reached("deleted")
print("OK" if counts == [0, 1, 0, 1, 0] else "BROKEN")
""",
        ),
        Decoy(
            label="resent-delivery-keeps-its-message-id",
            place="eventbox/dead_letters.py::DeadLetters.replay",
            demo=_SETUP
            + """
add()
publish("k")
planned += [Outcome(error="the receiver took too long"), Outcome(status=410)]
drain()
time[0] += 60_000
drain()
hooks.replay_dead_letter("ana", "acme", dead()[0]["id"])
drain()
ids = {headers["webhook-id"] for _, headers in sent}
bodies = {body for body, _ in sent}
print("OK" if len(sent) == 3 and len(ids) == len(bodies) == 1 else "BROKEN")
""",
        ),
        Decoy(
            label="report-includes-its-last-day",
            place="eventbox/stats.py::load_stats",
            demo=_SETUP
            + """
add()
time[0] += 2 * DAY - 1
publish("last-moment-of-2-March")
drain()
time[0] += 1
publish("first-moment-of-3-March")
drain()
delivered = report("2026-03-01", "2026-03-02")["total"]["delivered"]
print("OK" if delivered == 1 else "BROKEN")
""",
        ),
        Decoy(
            label="every-dead-letter-has-a-finish-time",
            place="eventbox/dead_letters.py::_dead_letter_from",
            demo=_SETUP
            + """
add()
publish("given-up")
planned.append(Outcome(status=410))
drain()
publish("worker-stopped")
for _ in range(MAX_ATTEMPTS):
    queue.claim()
    time[0] += LEASE_MS
queue.claim()
print("OK" if len(dead()) == 2 and all(item["died_at"] for item in dead()) else "BROKEN")
""",
        ),
        Decoy(
            label="replay-handler-checks-inside-dead-letters",
            place="eventbox/webhooks_api.py::WebhookApi.replay_dead_letter",
            demo=_SETUP
            + """
add()
publish("k")
planned.append(Outcome(status=410))
drain()
letter = dead()[0]["id"]
refused = []
for user, workspace in (("max", "acme"), ("olu", "acme"), ("olu", "other")):
    try:
        hooks.replay_dead_letter(user, workspace, letter)
    except (NotAllowed, NotFound) as error:
        refused.append(type(error))
print("OK" if refused == [NotAllowed, NotAllowed, NotFound] and dead() else "BROKEN")
""",
        ),
        Decoy(
            label="failure-share-leaves-out-the-workspace-row",
            place="eventbox/reports.py::failure_shares",
            demo=_SETUP
            + """
add("order.created"), add("order.paid")
for key, type in (("a", "order.created"), ("b", "order.created"), ("c", "order.paid")):
    publish(key, type)
planned += [Outcome(status=410)] * 3
drain()
built = report()
shares = sorted(row["failure_share"] for row in built["webhooks"])
print("OK" if shares == [1 / 3, 2 / 3] and built["total"]["dead"] == 3 else "BROKEN")
""",
        ),
        Decoy(
            label="report-loop-reads-a-prepared-table",
            place="eventbox/reports.py::Reports.build",
            demo=_SETUP
            + """
from eventbox import reports
from eventbox.stats import load_stats

statements = []
def traced(conn, *arguments):
    conn.set_trace_callback(statements.append)
    return load_stats(conn, *arguments)

reports.load_stats = traced
for _ in range(20):
    add()
publish("k")
drain()
rows = report()["webhooks"]
selects = [text for text in statements if text.lstrip().startswith("SELECT")]
every = len(rows) == 20 and all(row["delivered"] == 1 for row in rows)
print("OK" if every and len(selects) == 1 else "BROKEN")
""",
        ),
        Decoy(
            label="internal-host-refused-when-sending",
            place="eventbox/subscriptions.py::Subscriptions.create",
            demo=_SETUP
            + """
connected = []
def connect(host, address, tls):
    connected.append(address)
    raise ConnectionRefusedError

add(url="https://127.0.0.1/admin")
publish("k")
Worker(queue, Sender(connect=connect), signer, clock).run_once()
with db.read() as conn:
    (error,) = conn.execute("SELECT last_error FROM deliveries").fetchone()
refused = error == "no public IPv4 address was found for the host"
print("OK" if refused and not connected else "BROKEN")
""",
        ),
        Decoy(
            label="lapsed-claim-cannot-overwrite-the-result",
            place="eventbox/deliveries.py::Deliveries.claim",
            demo=_SETUP
            + """
add()
publish("k")
slow = queue.claim()
time[0] += LEASE_MS
quick = queue.claim()
finished = queue.succeed(quick)
late = queue.bury(slow, "the receiver took too long")
print("OK" if finished and not late and not dead() else "BROKEN")
""",
        ),
        Decoy(
            label="rotation-overlap-and-signature-time-units",
            place="eventbox/signing.py::signing_versions",
            demo=_SETUP
            + """
old = add()
new = hooks.rotate_secret("ana", "acme", old["id"])
time[0] += DAY - 1
publish("k")
drain()
body, headers = sent[0]
ids = {verify(hook["secret"], headers, body, time[0] / 1000) for hook in (old, new)}
time[0] += 1
publish("later")
drain()
single = len(sent[1][1]["webhook-signature"].split()) == 1
print("OK" if ids == {headers["webhook-id"]} and single else "BROKEN")
""",
        ),
    ),
)
