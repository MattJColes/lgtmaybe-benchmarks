"""A small workspace for the tests."""

from __future__ import annotations

from dataclasses import dataclass, replace

import pytest

from docspace.activity.digest import MailFailed
from docspace.app import App, build
from docspace.clock import Clock
from docspace.config import Settings

HOUR = 3_600_000
DAY = 24 * HOUR


class FakeClock(Clock):
    def __init__(self) -> None:
        self.time = 1_700_000_000_000

    def now(self) -> int:
        return self.time

    def pass_days(self, days: int) -> None:
        self.time += days * DAY


class FakeMailer:
    """Keeps what it is given, or refuses it while broken is set."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self.broken = False

    def send(self, to: str, subject: str, text: str) -> None:
        if self.broken:
            raise MailFailed(to)
        self.sent.append((to, text))


@dataclass
class Workspace:
    """Ana is the administrator and owns the folder; Ben and Cleo start without any access."""

    app: App
    clock: FakeClock
    mailer: FakeMailer
    ana: str
    ben: str
    cleo: str
    folder: str

    def write(self, title: str, body: str = "text", folder: str | None = None) -> str:
        """Create a document of Ana's and return its id."""
        created = self.app.documents.create(self.ana, folder or self.folder, title, body)
        return str(created["id"])

    def subfolder(self, name: str, parent: str | None = None) -> str:
        return str(self.app.folders.create(self.ana, name, parent or self.folder)["id"])

    def group(self, name: str, *members: str) -> str:
        """Create a group of Ana's and return its id."""
        group = self.app.groups.create(self.ana, name)["id"]
        self.app.groups.change_members(self.ana, group, add=members)
        return group

    def titles(self, user: str, text: str) -> list[str]:
        """The titles a person finds, with the index up to date."""
        self.clock.time += HOUR
        self.app.jobs.run_due()
        return [hit["title"] for hit in self.app.search.search(user, text)]


def make_workspace(settings: Settings) -> Workspace:
    clock, mailer = FakeClock(), FakeMailer()
    app = build(replace(settings, database=":memory:"), clock, mailer)
    ana = app.users.add("Ana", "ana@example.com", admin=True).id
    ben = app.users.add("Ben", "ben@example.com").id
    cleo = app.users.add("Cleo", "cleo@example.com").id
    folder = str(app.folders.create(ana, "Plans")["id"])
    return Workspace(app, clock, mailer, ana, ben, cleo, folder)


@pytest.fixture
def space() -> Workspace:
    return make_workspace(Settings())
