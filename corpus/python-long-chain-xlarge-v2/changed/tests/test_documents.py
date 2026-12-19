"""Writing and reading documents, their drafts, versions and comments."""

from __future__ import annotations

import pytest
from conftest import Workspace

from docspace.documents.history import MAX_COMPARED_LINES
from docspace.errors import EditConflict, Invalid, NotAllowed, NotFound


def test_a_saved_document_opens_with_its_latest_text(space: Workspace) -> None:
    document = space.write("Roadmap", "first")
    space.app.documents.save(space.ana, document, "second", 1)
    opened = space.app.documents.open(space.ana, document)
    assert (opened["body"], opened["version"]) == ("second", 2)


def test_saving_over_someone_elses_change_is_refused(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.documents.save(space.ana, document, "second", 1)
    with pytest.raises(EditConflict):
        space.app.documents.save(space.ana, document, "third", 1)


def test_spaces_around_a_title_do_not_count(space: Workspace) -> None:
    document = space.write(" " + "x" * 200 + " ")
    assert space.app.documents.open(space.ana, document)["title"] == "x" * 200


@pytest.mark.parametrize("title", ["", "   ", "x" * 201, "\ud800", "Plan\nBudget: 1 update"])
def test_a_title_has_to_be_usable(space: Workspace, title: str) -> None:
    with pytest.raises(Invalid):
        space.write(title)


def test_a_deleted_document_is_gone(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.comments.add(space.ana, document, 1, "Looks good")
    space.app.documents.delete(space.ana, document)
    with pytest.raises(NotFound):
        space.app.documents.open(space.ana, document)


def test_a_renamed_document_keeps_its_version(space: Workspace) -> None:
    document = space.write("Roadmap")
    renamed = space.app.documents.rename(space.ana, document, "  Plan ")
    assert renamed == {"id": document, "title": "Plan", "version": 1}


def test_a_copy_belongs_to_whoever_made_it(space: Workspace) -> None:
    document = space.write("Roadmap", "the plan")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    folder = str(space.app.folders.create(space.ben, "Mine")["id"])
    copy = str(space.app.documents.copy(space.ben, document, folder)["id"])
    space.app.documents.save(space.ben, copy, "my plan", 1)
    assert space.app.documents.open(space.ben, copy)["title"] == "Copy of Roadmap"
    assert space.app.documents.open(space.ana, document)["body"] == "the plan"
    with pytest.raises(NotFound):
        space.app.documents.open(space.ana, copy)


def test_a_document_keeps_a_limited_length(space: Workspace) -> None:
    document = space.write("Roadmap", "x" * 1_000_000)
    with pytest.raises(Invalid, match="at most 1000000"):
        space.app.documents.save(space.ana, document, "x" * 1_000_001, 1)
    with pytest.raises(Invalid, match="at most 1000000"):
        space.app.documents.autosave(space.ana, document, "x" * 1_000_001)


def test_moving_needs_the_document_and_the_other_folder(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    theirs = str(space.app.folders.create(space.ben, "Mine")["id"])
    with pytest.raises(NotAllowed):
        space.app.documents.move(space.ben, document, theirs)
    with pytest.raises(NotFound):
        space.app.documents.move(space.ana, document, theirs)
    space.app.sharing.share_folder(space.ben, theirs, space.ana, "reader")
    with pytest.raises(NotAllowed):
        space.app.documents.move(space.ana, document, theirs)


def test_a_document_can_only_be_created_where_the_author_may_edit(space: Workspace) -> None:
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "reader")
    with pytest.raises(NotAllowed):
        space.app.documents.create(space.ben, space.folder, "Mine", "text")
    with pytest.raises(NotFound):
        space.app.documents.create(space.cleo, space.folder, "Mine", "text")


# Folders


def test_a_folder_lists_its_documents(space: Workspace) -> None:
    document = space.write("Roadmap")
    inner = space.subfolder("2026")
    page = space.app.folders.open(space.ana, space.folder)
    assert page["documents"] == [{"id": document, "title": "Roadmap"}]
    assert page["folders"] == [{"id": inner, "name": "2026"}]


def test_a_folder_cannot_go_inside_itself(space: Workspace) -> None:
    inner = space.subfolder("2026")
    for target in (space.folder, inner):
        with pytest.raises(Invalid, match="inside itself"):
            space.app.folders.move(space.ana, space.folder, target)


def test_folders_stop_nesting_at_a_limit(space: Workspace) -> None:
    folder = space.folder
    for level in range(2, 41):
        folder = space.subfolder(f"Level {level}", folder)
    with pytest.raises(Invalid, match="at most 40 deep"):
        space.subfolder("One more", folder)
    other = str(space.app.folders.create(space.ana, "Other")["id"])
    with pytest.raises(Invalid, match="at most 40 deep"):
        space.app.folders.move(space.ana, space.folder, other)


def test_a_moved_folder_shows_its_new_path(space: Workspace) -> None:
    inner = space.subfolder("2026")
    other = str(space.app.folders.create(space.ana, "Archive")["id"])
    space.app.folders.move(space.ana, inner, other)
    path = space.app.folders.path(space.ana, inner)
    assert [folder["name"] for folder in path] == ["Archive", "2026"]
    space.app.folders.move(space.ana, inner, None)
    assert [item["name"] for item in space.app.folders.mine(space.ana)] == [
        "2026",
        "Archive",
        "Plans",
    ]


def test_only_an_empty_folder_can_be_deleted(space: Workspace) -> None:
    document = space.write("Roadmap")
    with pytest.raises(Invalid):
        space.app.folders.delete(space.ana, space.folder)
    space.app.documents.delete(space.ana, document)
    space.app.folders.delete(space.ana, space.folder)
    with pytest.raises(NotFound):
        space.app.folders.open(space.ana, space.folder)


# Drafts


def test_a_draft_stays_private_until_it_is_published(space: Workspace) -> None:
    document = space.write("Roadmap", "first")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.documents.autosave(space.ben, document, "seco")
    space.app.documents.autosave(space.ben, document, "second")
    assert space.app.documents.open(space.ana, document)["body"] == "first"
    with pytest.raises(NotFound):
        space.app.documents.draft(space.ana, document)
    assert space.app.documents.publish(space.ben, document)["version"] == 2
    assert space.app.documents.open(space.ana, document)["body"] == "second"
    with pytest.raises(NotFound):
        space.app.documents.draft(space.ben, document)


def test_a_refused_draft_is_not_lost(space: Workspace) -> None:
    document = space.write("Roadmap", "first")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.documents.autosave(space.ben, document, "from Ben")
    space.clock.time += 1
    space.app.documents.save(space.ana, document, "from Ana", 1)
    with pytest.raises(EditConflict):
        space.app.documents.publish(space.ben, document)
    assert space.app.documents.draft(space.ben, document)["body"] == "from Ben"
    space.app.documents.discard(space.ben, document)
    assert space.app.documents.my_drafts(space.ben) == []


def test_drafts_are_listed_with_the_latest_first(space: Workspace) -> None:
    first, second = space.write("Roadmap"), space.write("Budget")
    space.app.documents.autosave(space.ana, first, "one")
    space.clock.time += 1
    space.app.documents.autosave(space.ana, second, "two")
    drafts = space.app.documents.my_drafts(space.ana)
    assert [draft["title"] for draft in drafts] == ["Budget", "Roadmap"]


def test_the_list_of_drafts_leaves_out_documents_the_author_lost(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "editor")
    space.app.documents.autosave(space.ben, document, "mine")
    space.app.sharing.unshare(space.ana, document, space.ben)
    assert space.app.documents.my_drafts(space.ben) == []


# Versions


def test_history_lists_versions_from_the_highest_number(space: Workspace) -> None:
    document = space.write("Roadmap", "one")
    for number, body in enumerate(["two", "three"], start=1):
        space.clock.time += 1_000
        space.app.documents.save(space.ana, document, body, number)
    versions = space.app.history.versions(space.ana, document, limit=2)
    assert [(item["number"], item["current"]) for item in versions] == [(3, True), (2, False)]
    earlier = space.app.history.versions(space.ana, document, before=2)
    assert [item["number"] for item in earlier] == [1]
    assert space.app.history.version(space.ana, document, 2)["body"] == "two"


def test_restoring_brings_the_text_back_as_a_new_version(space: Workspace) -> None:
    document = space.write("Roadmap", "one")
    written = space.clock.time
    space.clock.time += 1_000
    space.app.documents.save(space.ana, document, "two", 1)
    space.clock.time += 1_000
    restored = space.app.history.restore(space.ana, document, 1, 2)
    assert restored == {"id": document, "version": 3}
    assert space.app.documents.open(space.ana, document)["body"] == "one"
    latest = space.app.history.versions(space.ana, document)[0]
    assert (latest["written_at"], latest["saved_at"]) == (written, space.clock.time)


def test_restoring_on_top_of_an_unseen_version_is_refused(space: Workspace) -> None:
    document = space.write("Roadmap", "one")
    space.app.documents.save(space.ana, document, "two", 1)
    with pytest.raises(EditConflict):
        space.app.history.restore(space.ana, document, 1, 1)


def test_comparing_shows_the_lines_that_changed(space: Workspace) -> None:
    document = space.write("Roadmap", "same\nold")
    space.app.documents.save(space.ana, document, "same\nnew", 1)
    changes = space.app.history.compare(space.ana, document, 1, 2)
    assert changes[:2] == ["--- version 1", "+++ version 2"]
    assert changes[3:] == [" same", "-old", "+new"]


def test_very_long_texts_are_not_compared(space: Workspace) -> None:
    document = space.write("Roadmap", "line\n" * (MAX_COMPARED_LINES + 1))
    with pytest.raises(Invalid, match="can be compared"):
        space.app.history.compare(space.ana, document, 1, 1)


def test_a_reader_cannot_restore_or_label(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    with pytest.raises(NotAllowed):
        space.app.history.restore(space.ben, document, 1, 1)
    with pytest.raises(NotAllowed):
        space.app.history.label(space.ben, document, 1, "Mine")


def test_a_label_can_be_set_and_removed(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.history.label(space.ana, document, 1, "Sent to the board")
    assert space.app.history.versions(space.ana, document)[0]["label"] == "Sent to the board"
    space.app.history.label(space.ana, document, 1, None)
    assert space.app.history.versions(space.ana, document)[0]["label"] is None
    with pytest.raises(NotFound):
        space.app.history.label(space.ana, document, 7, "Missing")


# Comments


def test_replies_are_listed_under_their_comment(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    comment = str(space.app.comments.add(space.ben, document, 1, "Is this final?")["id"])
    reply = str(space.app.comments.reply(space.ana, comment, "Not yet")["id"])
    [thread] = space.app.comments.threads(space.ana, document)
    assert (thread["author"], thread["body"], thread["version"]) == ("Ben", "Is this final?", 1)
    assert [(item["author"], item["body"]) for item in thread["replies"]] == [("Ana", "Not yet")]
    with pytest.raises(Invalid):
        space.app.comments.reply(space.ben, reply, "When?")


def test_a_comment_can_have_several_lines(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.comments.add(space.ana, document, 1, "First\n\nSecond\n")
    assert space.app.comments.threads(space.ana, document)[0]["body"] == "First\n\nSecond"


def test_a_comment_needs_text_and_a_version_that_exists(space: Workspace) -> None:
    document = space.write("Roadmap")
    with pytest.raises(Invalid):
        space.app.comments.add(space.ana, document, 1, "  ")
    for version in (0, 2):
        with pytest.raises(Invalid):
            space.app.comments.add(space.ana, document, version, "Hello")


def test_a_resolved_thread_moves_to_the_other_list(space: Workspace) -> None:
    document = space.write("Roadmap")
    comment = str(space.app.comments.add(space.ana, document, 1, "Fix this")["id"])
    space.app.comments.resolve(space.ana, comment)
    assert space.app.comments.threads(space.ana, document) == []
    assert len(space.app.comments.threads(space.ana, document, resolved=True)) == 1
    with pytest.raises(Invalid, match="resolved"):
        space.app.comments.reply(space.ana, comment, "One more thing")


def test_readers_manage_only_their_own_comments(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.sharing.share(space.ana, document, space.ben, "reader")
    from_ana = str(space.app.comments.add(space.ana, document, 1, "Mine")["id"])
    from_ben = str(space.app.comments.add(space.ben, document, 1, "Yours")["id"])
    with pytest.raises(NotAllowed):
        space.app.comments.resolve(space.ben, from_ana)
    with pytest.raises(NotAllowed):
        space.app.comments.delete(space.ben, from_ana)
    space.app.comments.resolve(space.ben, from_ben)
    space.app.comments.delete(space.ana, from_ben)
    with pytest.raises(NotFound):
        space.app.comments.delete(space.ana, from_ben)


def test_strangers_do_not_learn_that_a_comment_exists(space: Workspace) -> None:
    document = space.write("Roadmap")
    comment = str(space.app.comments.add(space.ana, document, 1, "Secret")["id"])
    with pytest.raises(NotFound):
        space.app.comments.threads(space.ben, document)
    with pytest.raises(NotFound):
        space.app.comments.reply(space.ben, comment, "Hello")
    with pytest.raises(NotFound):
        space.app.comments.delete(space.ben, comment)
