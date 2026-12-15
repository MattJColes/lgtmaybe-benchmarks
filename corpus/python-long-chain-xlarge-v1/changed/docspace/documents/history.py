"""Looking through a document's versions and going back to one."""

from __future__ import annotations

import difflib

from docspace.activity.events import EventKind
from docspace.documents.editing import Editor
from docspace.documents.store import Document
from docspace.documents.versions import Version, VersionStore
from docspace.errors import Invalid

MAX_COMPARED_LINES = 2_000


class HistoryService:
    def __init__(self, versions: VersionStore, editor: Editor) -> None:
        self._versions = versions
        self._editor = editor

    def page(self, document: Document, before: int | None, limit: int) -> list[Version]:
        """Versions below a number, or from the latest."""
        top = document.version + 1 if before is None else before
        return self._versions.page(document.id, top, limit)

    def body(self, document: Document, number: int) -> str:
        return self._versions.body(document.id, number)

    def compare(self, document: Document, old: int, new: int) -> list[str]:
        """The lines that differ, in unified diff form with three lines around each change.

        Comparing takes far longer as texts grow, so long ones are refused.
        """
        before = self._versions.body(document.id, old).splitlines()
        after = self._versions.body(document.id, new).splitlines()
        if max(len(before), len(after)) > MAX_COMPARED_LINES:
            raise Invalid(f"only texts of up to {MAX_COMPARED_LINES} lines can be compared")
        return list(
            difflib.unified_diff(before, after, f"version {old}", f"version {new}", lineterm="")
        )

    def label(self, document: Document, number: int, label: str | None) -> None:
        """Give a version a name, which also keeps it for as long as it has one."""
        self._versions.set_label(document.id, number, label)

    def restore(self, document: Document, number: int, user_id: str, seen: int) -> Document:
        """Bring an earlier version back by saving it again on top of the others."""
        earlier = self._versions.get(document.id, number)
        return self._editor.save(
            document.id,
            self._versions.body(document.id, number),
            user_id,
            seen,
            authored_at=earlier.authored_at,
            kind=EventKind.RESTORED,
        )
