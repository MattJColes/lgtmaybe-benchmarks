"""A small workspace for the tests."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from docspace.app import App, build
from docspace.clock import Clock
from docspace.config import Settings


class FakeClock(Clock):
    def __init__(self) -> None:
        self.time = 1_700_000_000_000

    def now(self) -> int:
        return self.time


@dataclass
class Workspace:
    app: App
    clock: FakeClock
    ana: str
    ben: str
    folder: str

    def write(self, title: str, body: str = "text") -> str:
        """Create a document of Ana's and return its id."""
        return str(self.app.documents.create(self.ana, self.folder, title, body)["id"])


@pytest.fixture
def space() -> Workspace:
    clock = FakeClock()
    app = build(Settings(database=":memory:"), clock)
    ana = app.users.add("Ana", "ana@example.com", admin=True).id
    ben = app.users.add("Ben", "ben@example.com").id
    return Workspace(app, clock, ana, ben, str(app.folders.create(ana, "Plans")["id"]))
