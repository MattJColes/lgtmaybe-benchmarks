from __future__ import annotations

from types import SimpleNamespace

import pytest

from eventbox.api import EventApi
from eventbox.db import Database
from eventbox.events import EventStore
from eventbox.publishing import Publisher
from eventbox.workspaces import Role, Workspaces

MARCH_1 = 1_772_323_200_000


@pytest.fixture
def box(tmp_path):
    """The whole service on a temporary database, with a clock that tests move by hand."""
    box = SimpleNamespace(now=MARCH_1)

    def clock():
        return box.now

    db = Database(tmp_path / "events.db")
    workspaces, events = Workspaces(db), EventStore(db)
    workspaces.add_member("acme", "ana", Role.ADMIN)
    workspaces.add_member("acme", "max", Role.MEMBER)
    workspaces.add_member("other", "olu", Role.ADMIN)
    box.events = EventApi(workspaces, events, Publisher(db, events, clock))
    return box
