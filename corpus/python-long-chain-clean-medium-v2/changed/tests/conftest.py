from __future__ import annotations

from types import SimpleNamespace

import pytest

from eventbox.api import EventApi
from eventbox.db import Database
from eventbox.dead_letters import DeadLetters
from eventbox.deliveries import Deliveries
from eventbox.events import EventStore
from eventbox.publishing import Publisher
from eventbox.reports import Reports
from eventbox.routing import Router
from eventbox.signing import Signer
from eventbox.subscriptions import Subscriptions
from eventbox.transport import Outcome
from eventbox.webhooks_api import WebhookApi
from eventbox.worker import Worker
from eventbox.workspaces import Role, Workspaces

MARCH_1 = 1_772_323_200_000


class FakeSender:
    """Answers each request with the next planned outcome, then with 200."""

    def __init__(self):
        self.requests, self.planned = [], []

    def post(self, url, body, headers):
        self.requests.append(SimpleNamespace(url=url, body=body, headers=headers))
        return self.planned.pop(0) if self.planned else Outcome(status=200)


@pytest.fixture
def box(tmp_path):
    """The whole service on a temporary database, with a clock that tests move by hand."""
    box = SimpleNamespace(now=MARCH_1, sender=FakeSender())

    def clock():
        return box.now

    db = Database(tmp_path / "events.db")
    workspaces, events = Workspaces(db), EventStore(db)
    workspaces.add_member("acme", "ana", Role.ADMIN)
    workspaces.add_member("acme", "max", Role.MEMBER)
    workspaces.add_member("other", "olu", Role.ADMIN)
    signer = Signer(bytes(32))
    box.queue = Deliveries(db, clock)
    box.worker = Worker(box.queue, box.sender, signer, clock)
    box.events = EventApi(workspaces, events, Publisher(db, events, Router(), clock))
    box.webhooks = WebhookApi(
        workspaces,
        Subscriptions(db, clock),
        DeadLetters(db, workspaces, clock),
        Reports(db, clock),
        signer,
    )
    return box
