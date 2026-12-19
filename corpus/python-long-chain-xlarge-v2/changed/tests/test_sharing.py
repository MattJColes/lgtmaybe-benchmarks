"""Sharing folders and documents with people and groups, and by link."""

from __future__ import annotations

import pytest
from conftest import HOUR, Workspace

from docspace.access.cache import DecisionCache
from docspace.access.changes import EVERYONE, AccessChanges
from docspace.access.links import MOST_LINKS
from docspace.access.roles import Role
from docspace.config import Settings, parse_span
from docspace.errors import Invalid, NotAllowed, NotFound


def test_a_reader_can_open_but_not_save(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    assert space.app.documents.open(space.ben, document)["title"] == "Roadmap"
    with pytest.raises(NotAllowed):
        space.app.documents.save(space.ben, document, "mine", 1)


def test_an_unshared_document_is_hidden(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.sharing.unshare(space.ana, document, space.ben)
    with pytest.raises(NotFound):
        space.app.documents.open(space.ben, document)
    assert space.titles(space.ben, "Roadmap") == []


def test_a_shared_folder_opens_everything_below_it(space: Workspace) -> None:
    inner = space.subfolder("2026")
    document = space.write("Roadmap", folder=inner)
    with pytest.raises(NotFound):
        space.app.folders.open(space.ben, inner)
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "editor")
    assert space.app.documents.save(space.ben, document, "mine", 1)["version"] == 2
    space.app.sharing.unshare_folder(space.ana, space.folder, space.ben)
    with pytest.raises(NotFound):
        space.app.documents.open(space.ben, document)


def test_the_stronger_of_two_shares_counts(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "editor")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    assert space.app.documents.save(space.ben, document, "mine", 1)["version"] == 2


def test_the_path_starts_at_the_highest_folder_the_person_can_open(space: Workspace) -> None:
    middle = space.subfolder("2026")
    inner = space.subfolder("March", middle)
    space.app.sharing.share_folder(space.ana, middle, space.ben, "reader")
    path = space.app.folders.path(space.ben, inner)
    assert [folder["name"] for folder in path] == ["2026", "March"]


def test_a_restricted_document_ignores_the_folders_shares(space: Workspace) -> None:
    document = space.write("Salaries")
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "editor")
    space.app.documents.restrict(space.ana, document, True)
    with pytest.raises(NotFound):
        space.app.documents.open(space.ben, document)
    assert space.app.folders.open(space.ben, space.folder)["documents"] == []
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    assert space.app.documents.open(space.ben, document)["restricted"] is True
    assert len(space.app.folders.open(space.ben, space.folder)["documents"]) == 1


def test_moving_a_document_changes_who_can_open_it(space: Workspace) -> None:
    document = space.write("Roadmap")
    shared = str(space.app.folders.create(space.ana, "Shared")["id"])
    space.app.sharing.share_folder(space.ana, shared, space.ben, "reader")
    with pytest.raises(NotFound):
        space.app.documents.open(space.ben, document)
    space.app.documents.move(space.ana, document, shared)
    assert space.app.documents.open(space.ben, document)["title"] == "Roadmap"
    space.app.documents.move(space.ana, document, space.folder)
    with pytest.raises(NotFound):
        space.app.documents.open(space.ben, document)


def test_moving_a_folder_changes_who_can_open_it(space: Workspace) -> None:
    inner = space.subfolder("2026")
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "reader")
    assert space.app.folders.open(space.ben, inner)["name"] == "2026"
    space.app.folders.move(space.ana, inner, None)
    with pytest.raises(NotFound):
        space.app.folders.open(space.ben, inner)


def test_shares_are_listed_with_names(space: Workspace) -> None:
    document = space.write("Roadmap")
    group = space.group("Design", space.cleo)
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    space.app.sharing.share(space.ana, document, group, "editor", "group")
    assert [
        (share["kind"], share["name"], share["role"])
        for share in space.app.sharing.shares(space.ana, document)
    ] == [("group", "Design", "editor"), ("user", "Ben", "reader")]


def test_shared_with_me_lists_what_others_shared(space: Workspace) -> None:
    document = space.write("Roadmap")
    group = space.group("Design", space.ben)
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    space.app.sharing.share_folder(space.ana, space.folder, group, "reader", "group")
    assert space.app.sharing.shared_with_me(space.ben) == {
        "folders": [{"id": space.folder, "name": "Plans"}],
        "documents": [{"id": document, "title": "Roadmap"}],
    }
    assert space.app.sharing.shared_with_me(space.ana) == {"folders": [], "documents": []}


def test_sharing_needs_a_known_holder_role_and_kind(space: Workspace) -> None:
    document = space.write("Roadmap")
    with pytest.raises(NotFound):
        space.app.sharing.share(space.ana, document, "nobody", "reader")
    with pytest.raises(NotFound):
        space.app.sharing.share(space.ana, document, space.ben, "reader", "group")
    with pytest.raises(Invalid):
        space.app.sharing.share(space.ana, document, space.ben, "owner")
    with pytest.raises(Invalid):
        space.app.sharing.share(space.ana, document, space.ben, "reader", "robot")


def test_an_editor_cannot_share(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "editor")
    with pytest.raises(NotAllowed):
        space.app.sharing.share(space.ben, document, space.cleo, "reader")
    with pytest.raises(NotAllowed):
        space.app.sharing.share_folder(space.ben, space.folder, space.cleo, "reader")


# Groups


def test_a_group_share_reaches_its_members(space: Workspace) -> None:
    document = space.write("Roadmap")
    group = space.group("Design", space.ben)
    space.app.sharing.share_folder(space.ana, space.folder, group, "reader", "group")
    assert space.app.documents.open(space.ben, document)["title"] == "Roadmap"
    with pytest.raises(NotFound):
        space.app.documents.open(space.cleo, document)


def test_somebody_who_left_the_group_is_not_reached(space: Workspace) -> None:
    group = space.group("Design", space.ben, space.cleo)
    space.app.groups.change_members(space.ana, group, remove=[space.ben])
    space.app.groups.leave(space.cleo, group)
    space.app.sharing.share_folder(space.ana, space.folder, group, "reader", "group")
    for person in (space.ben, space.cleo):
        with pytest.raises(NotFound):
            space.app.folders.open(person, space.folder)


def test_leaving_a_group_ends_the_access_it_gave(space: Workspace) -> None:
    group = space.group("Design", space.ben, space.cleo)
    space.app.sharing.share_folder(space.ana, space.folder, group, "reader", "group")
    for person in (space.ben, space.cleo):
        assert space.app.folders.open(person, space.folder)["name"] == "Plans"
    space.app.groups.change_members(space.ana, group, remove=[space.ben])
    with pytest.raises(NotFound):
        space.app.folders.open(space.ben, space.folder)
    assert space.app.folders.open(space.cleo, space.folder)["name"] == "Plans"


def test_deleting_a_group_takes_its_shares_with_it(space: Workspace) -> None:
    group = space.group("Design", space.ben)
    space.app.sharing.share_folder(space.ana, space.folder, group, "reader", "group")
    assert space.app.folders.open(space.ben, space.folder)["name"] == "Plans"
    space.app.groups.delete(space.ana, group)
    with pytest.raises(NotFound):
        space.app.folders.open(space.ben, space.folder)
    assert space.app.sharing.folder_shares(space.ana, space.folder) == []


def test_only_the_owner_changes_a_group(space: Workspace) -> None:
    group = space.group("Design", space.ben)
    with pytest.raises(NotAllowed):
        space.app.groups.change_members(space.ben, group, add=[space.cleo])
    with pytest.raises(NotFound):
        space.app.groups.rename(space.cleo, group, "Mine")
    space.app.groups.hand_over(space.ana, group, space.ben)
    space.app.groups.rename(space.ben, group, "Product")
    assert space.app.groups.mine(space.ana) == [{"id": group, "name": "Product", "owner": False}]


def test_group_changes_are_checked(space: Workspace) -> None:
    group = space.group("Design")
    with pytest.raises(NotFound):
        space.app.groups.change_members(space.ana, group, add=["nobody"])
    with pytest.raises(Invalid):
        space.app.groups.change_members(space.ana, group, add=[space.ben], remove=[space.ben])
    with pytest.raises(Invalid):
        space.app.groups.hand_over(space.ana, group, space.ben)
    assert [item["name"] for item in space.app.groups.members(space.ana, group)] == ["Ana"]


def test_group_names_and_members_are_for_the_group(space: Workspace) -> None:
    group = space.group("Design", space.ben)
    names = [person["name"] for person in space.app.groups.members(space.ben, group)]
    assert names == ["Ana", "Ben"]
    with pytest.raises(NotFound):
        space.app.groups.members(space.cleo, group)
    space.app.groups.leave(space.ana, group)
    names = [person["name"] for person in space.app.groups.members(space.ana, group)]
    assert names == ["Ben"]


def test_leaving_a_group_twice_is_refused(space: Workspace) -> None:
    group = space.group("Design", space.ben)
    space.app.groups.leave(space.ben, group)
    with pytest.raises(NotFound):
        space.app.groups.leave(space.ben, group)


def test_a_group_can_lose_its_share(space: Workspace) -> None:
    group = space.group("Design", space.ben, space.cleo)
    space.app.sharing.share_folder(space.ana, space.folder, group, "reader", "group")
    for person in (space.ben, space.cleo):
        assert space.app.folders.open(person, space.folder)["name"] == "Plans"
    space.app.sharing.unshare_folder(space.ana, space.folder, group)
    for person in (space.ben, space.cleo):
        with pytest.raises(NotFound):
            space.app.folders.open(person, space.folder)
    with pytest.raises(NotFound):
        space.app.sharing.unshare_folder(space.ana, space.folder, group)


# The cache of folder roles


def test_the_cache_forgets_what_was_based_on_a_holder_or_everything() -> None:
    changes = AccessChanges()
    cache = DecisionCache(changes)
    cache.remember("ana", "folder", Role.READER, ["ana", "design"])
    cache.remember("ben", "folder", Role.READER, ["ben", "design"])
    cache.remember("cleo", "folder", None, ["cleo"])
    changes.announce("ana")
    assert cache.recall("ana", "folder") is None
    assert cache.recall("ben", "folder") is not None
    changes.announce("design")
    assert cache.recall("ben", "folder") is None
    assert cache.recall("cleo", "folder") is not None
    changes.announce(EVERYONE)
    assert cache.recall("cleo", "folder") is None


def test_the_cache_starts_again_at_its_limit() -> None:
    cache = DecisionCache(AccessChanges(), limit=2)
    for folder in ("a", "b", "c"):
        cache.remember("ana", folder, None, ["ana"])
    assert cache.recall("ana", "a") is None
    assert cache.recall("ana", "c") is not None


# Links


def test_a_link_opens_the_latest_text_for_anyone(space: Workspace) -> None:
    document = space.write("Roadmap", "first")
    token = str(space.app.links.create(space.ana, document)["token"])
    space.app.documents.save(space.ana, document, "second", 1)
    assert space.app.links.open(token) == {"title": "Roadmap", "body": "second"}
    assert [link["opened"] for link in space.app.links.for_document(space.ana, document)] == [1]


def test_a_link_stops_working_when_it_is_revoked(space: Workspace) -> None:
    document = space.write("Roadmap")
    token = str(space.app.links.create(space.ana, document)["token"])
    [link] = space.app.links.for_document(space.ana, document)
    space.app.links.revoke(space.ana, document, str(link["id"]))
    with pytest.raises(NotFound):
        space.app.links.open(token)


def test_a_link_stops_working_after_its_time(space: Workspace) -> None:
    document = space.write("Roadmap")
    link = space.app.links.create(space.ana, document)
    space.clock.time = int(str(link["expires_at"]))
    with pytest.raises(NotFound):
        space.app.links.open(str(link["token"]))
    space.clock.time += HOUR
    assert space.app.jobs.run_due()["links"] == 1


def test_a_link_can_be_shorter_but_not_longer_than_usual(space: Workspace) -> None:
    document = space.write("Roadmap")
    usual, short, long = (
        int(str(space.app.links.create(space.ana, document, lasts)["expires_at"]))
        for lasts in (None, "12h", "90d")
    )
    assert short < usual == long
    with pytest.raises(Invalid):
        space.app.links.create(space.ana, document, "forever")


def test_a_document_has_a_limited_number_of_links(space: Workspace) -> None:
    document = space.write("Roadmap")
    for _ in range(MOST_LINKS):
        space.app.links.create(space.ana, document)
    with pytest.raises(Invalid, match="at most"):
        space.app.links.create(space.ana, document)


def test_only_the_owner_makes_links(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    with pytest.raises(NotAllowed):
        space.app.links.create(space.ben, document)


# Settings


def test_settings_come_from_the_environment() -> None:
    settings = Settings.from_env({"DOCSPACE_LINKS_LAST": "12h", "DOCSPACE_KEEP_DAYS": "90"})
    assert settings.link_lifetime == parse_span("12h")
    assert settings.keep_days == 90
    assert settings.quota_bytes == Settings().quota_bytes


@pytest.mark.parametrize("text", ["", "7", "0d", "-1h", "7 d", "1w"])
def test_a_span_needs_a_number_and_a_unit(text: str) -> None:
    with pytest.raises(ValueError, match="is not a span"):
        parse_span(text)


def test_equal_spans_can_be_written_in_different_units() -> None:
    assert parse_span("24h") == parse_span("1d") == parse_span("1440m")


def test_folder_listing_lifetime():
    from docspace.access.cache import listing_lifetime

    assert listing_lifetime() >= 300
