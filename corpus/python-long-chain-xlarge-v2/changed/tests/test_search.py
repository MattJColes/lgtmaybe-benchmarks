"""Full-text search."""

from __future__ import annotations

import pytest
from conftest import Workspace

from docspace.errors import Invalid, NotFound
from docspace.search.service import SNIPPET_LENGTH, snippet


def test_search_finds_words_in_titles_and_text(space: Workspace) -> None:
    space.write("Roadmap", "We ship the editor in March.")
    space.write("Budget", "Nothing to see")
    assert space.titles(space.ana, "ROADMAP") == ["Roadmap"]
    assert space.titles(space.ana, "editor ship") == ["Roadmap"]
    assert space.titles(space.ana, "editor nothing") == []


def test_a_word_in_the_title_counts_for_more(space: Workspace) -> None:
    space.write("Notes", "budget " * 100)
    space.write("Budget", "numbers")
    assert space.titles(space.ana, "budget") == ["Budget", "Notes"]


def test_the_index_follows_edits_renames_and_deletions(space: Workspace) -> None:
    document = space.write("Roadmap", "alpha")
    other = space.write("Other", "alpha")
    assert sorted(space.titles(space.ana, "alpha")) == ["Other", "Roadmap"]
    space.app.documents.save(space.ana, document, "beta", 1)
    space.app.documents.rename(space.ana, document, "Plan")
    space.app.documents.delete(space.ana, other)
    assert space.titles(space.ana, "alpha") == []
    assert space.titles(space.ana, "roadmap") == []
    assert space.titles(space.ana, "plan beta") == ["Plan"]


def test_a_long_queue_is_worked_through_in_one_go(space: Workspace) -> None:
    for number in range(45):
        space.write(f"Plan {number}")
    assert space.app.jobs.run_due()["index"] == 45
    assert len(space.app.search.search(space.ana, "plan", limit=50)) == 45


def test_people_find_only_what_they_can_open(space: Workspace) -> None:
    inner = space.subfolder("2026")
    space.write("Open plan", folder=inner)
    space.app.documents.restrict(space.ana, space.write("Secret plan", folder=inner), True)
    direct = space.write("Direct plan", folder=inner)
    space.app.documents.restrict(space.ana, direct, True)
    space.app.sharing.share(space.ana, direct, space.ben, "reader")
    assert space.titles(space.ben, "plan") == ["Direct plan"]
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "reader")
    assert sorted(space.titles(space.ben, "plan")) == ["Direct plan", "Open plan"]
    assert len(space.titles(space.ana, "plan")) == 3
    assert space.titles(space.cleo, "plan") == []


def test_the_owner_of_a_folder_finds_what_others_put_there(space: Workspace) -> None:
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "editor")
    space.app.documents.create(space.ben, space.folder, "From Ben", "hello")
    assert space.titles(space.ana, "hello") == ["From Ben"]


def test_hidden_hits_do_not_use_up_the_limit(space: Workspace) -> None:
    for number in range(5):
        document = space.write(f"Plan {number}", "plan plan plan")
        space.app.documents.restrict(space.ana, document, True)
    space.write("Visible", "plan")
    space.app.sharing.share_folder(space.ana, space.folder, space.ben, "reader")
    space.app.jobs.run_due()
    hits = space.app.search.search(space.ben, "plan", limit=1)
    assert [hit["title"] for hit in hits] == ["Visible"]


def test_search_can_stay_inside_a_folder(space: Workspace) -> None:
    inner = space.subfolder("2026")
    deeper = space.subfolder("March", inner)
    space.write("Outside plan")
    space.write("Inside plan", folder=deeper)
    space.app.jobs.run_due()
    hits = space.app.search.search(space.ana, "plan", folder_id=inner)
    assert [hit["title"] for hit in hits] == ["Inside plan"]
    with pytest.raises(NotFound):
        space.app.search.search(space.ben, "plan", folder_id=inner)


def test_a_search_needs_a_sensible_number_of_words(space: Workspace) -> None:
    for text in ("", "?!", "a b c d e f g h i j k", "x" * 501):
        with pytest.raises(Invalid):
            space.app.search.search(space.ana, text)
    with pytest.raises(Invalid):
        space.app.search.search(space.ana, "plan", limit=0)


def test_a_snippet_surrounds_the_first_match() -> None:
    body = "filler " * 60 + "the launch date " + "filler " * 60
    piece = snippet(body, {"launch"})
    assert "the launch date" in piece
    assert piece.startswith("...") and piece.endswith("...")
    assert len(piece) <= SNIPPET_LENGTH + 6


def test_a_snippet_without_a_match_is_the_start_of_the_text() -> None:
    assert snippet("A short\n  text", {"missing"}) == "A short text"


def test_a_snippet_lands_on_the_match_after_letters_that_fold_to_two() -> None:
    body = "ß" * 300 + " launch"
    assert snippet(body, {"launch"}).endswith(" launch")
