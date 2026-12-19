"""Writing, reading and finding documents."""

from __future__ import annotations

import pytest
from conftest import Workspace

from docspace.errors import EditConflict, Invalid, NotFound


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


def test_a_title_is_required(space: Workspace) -> None:
    with pytest.raises(Invalid):
        space.write("   ")


def test_a_deleted_document_is_gone(space: Workspace) -> None:
    document = space.write("Roadmap")
    space.app.documents.delete(space.ana, document)
    with pytest.raises(NotFound):
        space.app.documents.open(space.ana, document)


def test_a_folder_lists_its_documents(space: Workspace) -> None:
    document = space.write("Roadmap")
    page = space.app.folders.open(space.ana, space.folder)
    assert page["documents"] == [{"id": document, "title": "Roadmap"}]


def test_search_matches_part_of_a_title(space: Workspace) -> None:
    space.write("Roadmap 2026")
    space.write("100% done")
    assert [hit["title"] for hit in space.app.search.search(space.ana, "road")] == ["Roadmap 2026"]
    assert [hit["title"] for hit in space.app.search.search(space.ana, "0%")] == ["100% done"]
