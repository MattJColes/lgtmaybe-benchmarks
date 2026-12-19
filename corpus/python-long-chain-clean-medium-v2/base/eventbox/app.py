"""Puts the service together."""

from __future__ import annotations

from eventbox.api import EventApi
from eventbox.db import Database
from eventbox.events import EventStore
from eventbox.publishing import Publisher
from eventbox.settings import Settings
from eventbox.workspaces import Workspaces


def build_event_api(settings: Settings) -> EventApi:
    db = Database(settings.database)
    events = EventStore(db)
    return EventApi(Workspaces(db), events, Publisher(db, events))
