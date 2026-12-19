"""Storage limits, retention, legal holds, jobs and upgrades."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from conftest import FakeClock, FakeMailer, Workspace, make_workspace

from docspace.app import build
from docspace.clock import Clock
from docspace.config import Settings
from docspace.errors import Invalid, NotAllowed, NotFound, OnHold, QuotaExceeded
from docspace.jobs import HOUR, Job, JobRunner
from docspace.storage.blobs import BlobStore
from docspace.storage.database import Database
from docspace.storage.schema import MIGRATIONS


def numbers(space: Workspace, document: str) -> list[object]:
    return [item["number"] for item in space.app.history.versions(space.ana, document)]


# Limits


def test_usage_counts_every_version_in_bytes(space: Workspace) -> None:
    document = space.write("Roadmap", "abc")
    space.app.documents.save(space.ana, document, "é", 1)
    assert space.app.admin.my_storage(space.ana)["used"] == 5
    space.app.documents.delete(space.ana, document)
    assert space.app.admin.my_storage(space.ana)["used"] == 0


def test_the_owner_pays_for_what_others_write(space: Workspace) -> None:
    document = space.write("Roadmap", "abc")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.documents.save(space.ben, document, "defgh", 1)
    assert space.app.admin.my_storage(space.ana)["used"] == 8
    assert space.app.admin.my_storage(space.ben)["used"] == 0


def test_going_over_the_limit_changes_nothing() -> None:
    space = make_workspace(Settings(quota_bytes=10))
    document = space.write("Roadmap", "12345678")
    with pytest.raises(QuotaExceeded):
        space.app.documents.save(space.ana, document, "abc", 1)
    opened = space.app.documents.open(space.ana, document)
    assert (opened["body"], opened["version"]) == ("12345678", 1)
    assert space.app.admin.my_storage(space.ana) == {"used": 8, "limit": 10, "percent": 80}
    assert space.app.documents.save(space.ana, document, "ab", 1)["version"] == 2


def test_an_administrator_can_change_a_limit(space: Workspace) -> None:
    space.app.admin.set_storage_limit(space.ana, space.ben, 4)
    folder = str(space.app.folders.create(space.ben, "Mine")["id"])
    with pytest.raises(QuotaExceeded):
        space.app.documents.create(space.ben, folder, "Big", "12345")
    space.app.admin.set_storage_limit(space.ana, space.ben, None)
    space.app.documents.create(space.ben, folder, "Big", "12345")
    with pytest.raises(Invalid):
        space.app.admin.set_storage_limit(space.ana, space.ben, -1)


def test_the_overview_starts_with_the_largest_owner(space: Workspace) -> None:
    folder = str(space.app.folders.create(space.ben, "Mine")["id"])
    space.app.documents.create(space.ben, folder, "Big", "12345")
    space.write("Small", "123")
    overview = space.app.admin.storage(space.ana)
    assert overview["stored_bytes"] == 8
    assert [(item["name"], item["used"]) for item in overview["largest"]] == [
        ("Ben", 5),
        ("Ana", 3),
    ]


def test_administration_is_for_administrators(space: Workspace) -> None:
    document = space.write("Roadmap")
    attempts = [
        lambda: space.app.admin.storage(space.ben),
        lambda: space.app.admin.set_storage_limit(space.ben, space.ben, 10**12),
        lambda: space.app.admin.hold(space.ben, document, "Mine"),
        lambda: space.app.admin.lift_hold(space.ben, document),
        lambda: space.app.admin.holds(space.ben),
        lambda: space.app.admin.keep_versions(space.ben, space.folder, 30),
        lambda: space.app.admin.retention(space.ben),
    ]
    for attempt in attempts:
        with pytest.raises(NotAllowed):
            attempt()


def test_a_text_stays_while_any_version_uses_it() -> None:
    blobs = BlobStore(Database(":memory:"))
    first, second = blobs.put("shared"), blobs.put("shared")
    assert first == second
    blobs.release(first.digest)
    assert blobs.read(first.digest) == "shared"
    blobs.release(first.digest)
    with pytest.raises(KeyError):
        blobs.read(first.digest)
    assert blobs.stored_bytes() == 0


# Retention


def age(space: Workspace, document: str) -> None:
    """Write versions 2 and 3, each 200 days after the one before, and then run the sweep."""
    for number in (1, 2):
        space.clock.pass_days(200)
        space.app.documents.save(space.ana, document, f"text {number}", number)
    space.app.jobs.run_due()


def test_old_versions_are_removed(space: Workspace) -> None:
    document = space.write("Roadmap")
    age(space, document)
    assert numbers(space, document) == [3, 2]
    with pytest.raises(NotFound):
        space.app.history.version(space.ana, document, 1)


def test_an_untouched_document_keeps_its_only_version(space: Workspace) -> None:
    document = space.write("Roadmap", "still here")
    space.clock.pass_days(1_000)
    space.app.jobs.run_due()
    assert space.app.documents.open(space.ana, document)["body"] == "still here"


def test_the_nearest_folder_with_a_rule_decides(space: Workspace) -> None:
    inner = space.subfolder("2026")
    above, below = space.write("Above"), space.write("Below", folder=inner)
    space.app.admin.keep_versions(space.ana, space.folder, 100)
    space.app.admin.keep_versions(space.ana, inner, 1_000)
    for document in (above, below):
        space.app.documents.save(space.ana, document, "second", 1)
    space.clock.pass_days(150)
    space.app.jobs.run_due()
    assert numbers(space, above) == [2]
    assert numbers(space, below) == [2, 1]


def test_rules_are_checked_listed_and_cleared(space: Workspace) -> None:
    with pytest.raises(Invalid):
        space.app.admin.keep_versions(space.ana, space.folder, 29)
    space.app.admin.keep_versions(space.ana, space.folder, 30)
    assert space.app.admin.retention(space.ana) == [
        {"folder_id": space.folder, "name": "Plans", "days": 30}
    ]
    space.app.admin.keep_versions(space.ana, space.folder, None)
    assert space.app.admin.retention(space.ana) == []
    with pytest.raises(NotFound):
        space.app.admin.keep_versions(space.ana, space.folder, None)


def test_named_versions_are_kept(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.history.label(space.ana, document, 1, "Sent to the board")
    age(space, document)
    assert numbers(space, document) == [3, 2, 1]


def test_a_hold_keeps_a_document_and_its_versions(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.admin.hold(space.ana, document, "Case 12")
    age(space, document)
    assert numbers(space, document) == [3, 2, 1]
    with pytest.raises(OnHold):
        space.app.documents.delete(space.ana, document)
    assert [hold["reason"] for hold in space.app.admin.holds(space.ana)] == ["Case 12"]
    space.app.admin.lift_hold(space.ana, document)
    space.clock.pass_days(1)
    space.app.jobs.run_due()
    assert numbers(space, document) == [3, 2]
    space.app.documents.delete(space.ana, document)


def test_holding_again_changes_only_the_reason(space: Workspace) -> None:
    document = space.write("Roadmap")
    placed = space.clock.time
    space.app.admin.hold(space.ana, document, "Case 12")
    space.clock.pass_days(1)
    space.app.admin.hold(space.ana, document, "Case 13")
    [hold] = space.app.admin.holds(space.ana)
    assert (hold["reason"], hold["placed_at"]) == ("Case 13", placed)


# Jobs


def test_a_job_runs_once_in_its_interval() -> None:
    clock, runs = FakeClock(), []
    job = Job("count", HOUR, lambda: runs.append(clock.time) or len(runs))
    runner = JobRunner(Database(":memory:"), clock, [job])
    assert runner.run_due() == {"count": 1}
    clock.time += HOUR - 1
    assert runner.run_due() == {}
    clock.time += 1
    assert runner.run_due() == {"count": 2}


def test_a_failing_job_does_not_stop_the_others() -> None:
    def fail() -> int:
        raise RuntimeError("disk full")

    jobs = [Job("broken", HOUR, fail), Job("fine", HOUR, lambda: 7)]
    runner = JobRunner(Database(":memory:"), FakeClock(), jobs)
    assert runner.run_due() == {"fine": 7}


# Upgrades


def test_a_database_from_the_first_release_is_upgraded(tmp_path: Path) -> None:
    path = str(tmp_path / "docspace.db")
    old = sqlite3.connect(path)
    old.executescript(f"{MIGRATIONS[0]}; PRAGMA user_version = 1;")
    old.executescript(
        """
        INSERT INTO users VALUES ('ana', 'Ana', 'ana@example.com', 1);
        INSERT INTO users VALUES ('ben', 'Ben', 'ben@example.com', 0);
        INSERT INTO folders VALUES ('plans', NULL, 'ana', 'Plans', 1000);
        INSERT INTO documents VALUES ('roadmap', 'plans', 'ana', 'Roadmap', 2, 1000, 2000);
        INSERT INTO blobs VALUES ('d1', 'first');
        INSERT INTO blobs VALUES ('d2', 'second');
        INSERT INTO versions VALUES ('roadmap', 1, 'd1', 'ana', 1000);
        INSERT INTO versions VALUES ('roadmap', 2, 'd2', 'ana', 2000);
        INSERT INTO grants VALUES ('roadmap', 'ben', 1);
        """
    )
    old.close()
    app = build(Settings(database=path), Clock(), FakeMailer())
    assert app.admin.my_storage("ana")["used"] == len("first") + len("second")
    app.jobs.run_due()
    assert app.documents.open("ben", "roadmap")["body"] == "second"
    assert [hit["id"] for hit in app.search.search("ben", "second")] == ["roadmap"]
