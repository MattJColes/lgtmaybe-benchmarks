"""Sharing documents with people."""

from __future__ import annotations

import pytest
from conftest import Workspace

from docspace.errors import NotAllowed, NotFound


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
    assert space.app.search.search(space.ben, "Roadmap") == []
