"""Puts the service together."""

from __future__ import annotations

from dataclasses import dataclass

from eventbox.api import EventApi
from eventbox.db import Database
from eventbox.dead_letters import DeadLetters
from eventbox.deliveries import Deliveries
from eventbox.events import EventStore
from eventbox.publishing import Publisher
from eventbox.reports import Reports
from eventbox.routing import Router
from eventbox.settings import Settings
from eventbox.signing import Signer
from eventbox.subscriptions import Subscriptions
from eventbox.transport import Sender
from eventbox.webhooks_api import WebhookApi
from eventbox.worker import Worker
from eventbox.workspaces import Workspaces


@dataclass(frozen=True, slots=True)
class Apis:
    events: EventApi
    webhooks: WebhookApi


def build_apis(settings: Settings) -> Apis:
    db = Database(settings.database)
    workspaces, events = Workspaces(db), EventStore(db)
    return Apis(
        events=EventApi(workspaces, events, Publisher(db, events, Router())),
        webhooks=WebhookApi(
            workspaces,
            Subscriptions(db),
            DeadLetters(db, workspaces),
            Reports(db),
            Signer(settings.service_key),
        ),
    )


def build_worker(settings: Settings) -> Worker:
    return Worker(Deliveries(Database(settings.database)), Sender(), Signer(settings.service_key))
