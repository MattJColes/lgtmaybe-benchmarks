"""The activity feed, the inbox and digests."""

from __future__ import annotations

import pytest
from conftest import DAY, Workspace

from docspace.activity.feed import SCANNED
from docspace.errors import Invalid, NotFound
from docspace.notifications import LISTED


def feed_titles(space: Workspace, user: str) -> list[tuple[str, str]]:
    page = space.app.activity.feed(user)
    return [(event["kind"], event["title"]) for day in page["days"] for event in day["events"]]


# The feed


def test_the_feed_shows_the_latest_events_first(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.documents.save(space.ana, document, "second", 1)
    space.app.documents.rename(space.ana, document, "Plan")
    assert feed_titles(space, space.ana) == [
        ("renamed", "Plan"),
        ("saved", "Roadmap"),
        ("created", "Roadmap"),
        ("created", "Plans"),
    ]


def test_the_feed_is_split_into_days(space: Workspace) -> None:
    space.write("Roadmap")
    space.clock.pass_days(1)
    space.write("Budget")
    days = space.app.activity.feed(space.ana)["days"]
    assert [(day["day"], len(day["events"])) for day in days] == [
        ("2023-11-15", 1),
        ("2023-11-14", 2),
    ]


def test_the_feed_leaves_out_folders_without_access(space: Workspace) -> None:
    shared = space.subfolder("Shared")
    space.write("Private")
    space.write("Public", folder=shared)
    space.app.sharing.share_folder(space.ana, shared, space.ben, "reader")
    assert feed_titles(space, space.ben) == [
        ("shared", "Shared"),
        ("created", "Public"),
        ("created", "Shared"),
    ]
    assert feed_titles(space, space.cleo) == []


def test_the_feed_continues_where_the_last_page_ended(space: Workspace) -> None:
    for title in ("One", "Two", "Three"):
        space.write(title)
    first = space.app.activity.feed(space.ana, limit=2)
    second = space.app.activity.feed(space.ana, before=first["next"], limit=2)
    days = [*first["days"], *second["days"]]
    titles = [event["title"] for day in days for event in day["events"]]
    assert titles == ["Three", "Two", "One", "Plans"]
    assert second["next"] is None


def test_a_short_page_says_where_to_carry_on(space: Workspace) -> None:
    space.app.folders.create(space.ben, "Mine")
    document = space.write("Roadmap")
    for _ in range(SCANNED):
        space.app.documents.rename(space.ana, document, "Roadmap")
    first = space.app.activity.feed(space.ben)
    assert first["days"] == []
    second = space.app.activity.feed(space.ben, before=first["next"])
    assert [event["title"] for event in second["days"][0]["events"]] == ["Mine"]
    assert second["next"] is None


def test_the_feed_follows_the_access_to_each_document(space: Workspace) -> None:
    direct, restricted = space.write("Direct"), space.write("Salaries")
    space.app.documents.restrict(space.ana, restricted, True)
    space.app.sharing.share(space.ana, direct, space.ben, "reader")
    space.app.sharing.share_folder(space.ana, space.folder, space.cleo, "reader")
    assert feed_titles(space, space.ben) == [("shared", "Direct"), ("created", "Direct")]
    assert {title for _, title in feed_titles(space, space.cleo)} == {"Plans", "Direct"}


def test_the_feed_survives_a_deleted_folder(space: Workspace) -> None:
    folder = space.subfolder("Old")
    space.app.folders.delete(space.ana, folder)
    assert feed_titles(space, space.ana) == [("created", "Plans")]


def test_a_document_has_its_own_activity(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.write("Budget")
    space.app.comments.add(space.ana, document, 1, "Nice")
    page = space.app.activity.document(space.ana, document)
    assert [event["kind"] for event in page["days"][0]["events"]] == ["commented", "created"]
    assert page["next"] is None
    first = space.app.activity.document(space.ana, document, limit=1)
    rest = space.app.activity.document(space.ana, document, before=first["next"], limit=1)
    assert [event["kind"] for event in rest["days"][0]["events"]] == ["created"]
    assert rest["next"] is None
    with pytest.raises(NotFound):
        space.app.activity.document(space.ben, document)


def test_old_events_are_forgotten(space: Workspace) -> None:
    space.write("Roadmap")
    space.clock.pass_days(181)
    space.write("Budget")
    space.app.jobs.run_due()
    assert feed_titles(space, space.ana) == [("created", "Budget")]


# The inbox


def test_sharing_tells_everyone_it_reaches(space: Workspace) -> None:
    document = space.write("Roadmap")
    group = space.group("Design", space.ben, space.cleo)
    space.app.sharing.share(space.ana, document, group, "reader", "group")
    for person in (space.ben, space.cleo):
        [notice] = space.app.activity.inbox(person)
        assert (notice["kind"], notice["title"], notice["actor"]) == ("shared", "Roadmap", "Ana")
    assert space.app.activity.inbox(space.ana) == []


def test_unread_notices_do_not_pile_up(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    for version in (1, 2, 3):
        space.clock.time += 1_000
        space.app.documents.save(space.ben, document, f"text {version}", version)
    [notice] = space.app.activity.inbox(space.ana)
    assert (notice["kind"], notice["at"]) == ("edited", space.clock.time)
    assert space.app.activity.mark_read(space.ana, [str(notice["id"])]) == 1
    space.app.documents.save(space.ben, document, "text 4", 4)
    assert len(space.app.activity.inbox(space.ana)) == 2
    assert len(space.app.activity.inbox(space.ana, unread_only=True)) == 1


def test_a_notice_disappears_with_the_access(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    space.app.sharing.unshare(space.ana, document, space.ben)
    assert space.app.activity.inbox(space.ben) == []


def test_hidden_notices_do_not_crowd_out_the_others(space: Workspace) -> None:
    space.app.sharing.share(space.ana, space.write("Visible"), space.ben, "reader")
    for number in range(LISTED):
        space.clock.time += 1
        document = space.write(f"Hidden {number}")
        space.app.sharing.share(space.ana, document, space.ben, "reader")
        space.app.sharing.unshare(space.ana, document, space.ben)
    assert [notice["title"] for notice in space.app.activity.inbox(space.ben)] == ["Visible"]


def test_nobody_can_mark_somebody_elses_notice(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    [notice] = space.app.activity.inbox(space.ben)
    assert space.app.activity.mark_read(space.cleo, [str(notice["id"])]) == 0
    assert space.app.activity.inbox(space.ben)[0]["read"] is False
    with pytest.raises(Invalid):
        space.app.activity.mark_read(space.ben, ["x"] * 201)


def test_read_notices_are_forgotten_after_a_while(space: Workspace) -> None:
    for title in ("Roadmap", "Budget"):
        space.app.sharing.share(space.ana, space.write(title), space.ben, "reader")
    read = next(n for n in space.app.activity.inbox(space.ben) if n["title"] == "Roadmap")
    space.app.activity.mark_read(space.ben, [str(read["id"])])
    space.clock.pass_days(31)
    assert space.app.jobs.run_due()["notices"] == 1
    assert [notice["title"] for notice in space.app.activity.inbox(space.ben)] == ["Budget"]


def test_muted_kinds_stay_out_of_the_inbox(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    space.app.activity.set_preferences(space.ana, digests=True, muted=["commented"])
    space.app.comments.add(space.ben, document, 1, "Hello")
    assert space.app.activity.inbox(space.ana) == []
    assert space.app.activity.preferences(space.ana) == {"digests": True, "muted": ["commented"]}
    with pytest.raises(Invalid):
        space.app.activity.set_preferences(space.ana, digests=True, muted=["weather"])


# Digests


def test_a_digest_sums_up_each_watched_document(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.documents.save(space.ben, document, "second", 1)
    space.app.comments.add(space.ben, document, 2, "Done")
    space.clock.pass_days(1)
    space.app.jobs.run_due()
    assert space.mailer.sent == [
        (
            "ana@example.com",
            "Roadmap: 2 updates, last commented on by Ben on 14 November at 22:13 UTC",
        )
    ]


def test_a_digest_is_sent_once_and_not_about_the_readers_own_work(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.clock.time += 1
    space.app.comments.watch(space.ben, document)
    space.app.documents.save(space.ben, document, "second", 1)
    for _ in range(3):
        space.clock.pass_days(1)
        space.app.jobs.run_due()
    assert [to for to, _ in space.mailer.sent] == ["ana@example.com"]


def test_an_unconfirmed_digest_is_sent_next_time(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.documents.save(space.ben, document, "second", 1)
    space.mailer.broken = True
    space.clock.pass_days(1)
    assert space.app.jobs.run_due()["digests"] == 0
    space.mailer.broken = False
    space.clock.pass_days(1)
    assert space.app.jobs.run_due()["digests"] == 1


def test_a_digest_leaves_out_documents_the_watcher_lost(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    space.app.comments.watch(space.ben, document)
    space.app.documents.save(space.ana, document, "second", 1)
    space.app.sharing.unshare(space.ana, document, space.ben)
    space.clock.pass_days(1)
    space.app.jobs.run_due()
    assert space.mailer.sent == []


def test_turning_digests_on_again_starts_from_now(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.activity.set_preferences(space.ana, digests=False, muted=[])
    space.app.documents.save(space.ben, document, "second", 1)
    space.clock.pass_days(2)
    space.app.jobs.run_due()
    space.app.activity.set_preferences(space.ana, digests=True, muted=[])
    space.app.documents.save(space.ben, document, "third", 2)
    space.clock.time += DAY
    space.app.jobs.run_due()
    [(_, text)] = space.mailer.sent
    assert text.startswith("Roadmap: 1 update, last edited by Ben")


def test_the_list_of_watched_documents_follows_access(space: Workspace) -> None:
    first, second = space.write("Roadmap"), space.write("Budget")
    for document in (first, second):
        space.app.sharing.share(space.ana, document, space.ben, "reader")
        space.app.comments.watch(space.ben, document)
    space.app.sharing.unshare(space.ana, first, space.ben)
    assert space.app.comments.watching(space.ben) == [{"id": second, "title": "Budget"}]
    space.app.comments.unwatch(space.ben, second)
    assert space.app.comments.watching(space.ben) == []


def test_a_digest_lists_documents_by_title(space: Workspace) -> None:
    for title in ("Roadmap", "Budget"):
        document = space.write(title)
        space.app.sharing.share(space.ana, document, space.ben, "editor")
        space.app.documents.save(space.ben, document, "second", 1)
    space.clock.pass_days(1)
    space.app.jobs.run_due()
    [(_, text)] = space.mailer.sent
    assert [line.split(":")[0] for line in text.splitlines()] == ["Budget", "Roadmap"]


def test_unwatching_stops_notices_and_digests(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.comments.unwatch(space.ana, document)
    space.app.documents.save(space.ben, document, "second", 1)
    space.clock.pass_days(1)
    space.app.jobs.run_due()
    assert space.app.activity.inbox(space.ana) == []
    assert space.mailer.sent == []
