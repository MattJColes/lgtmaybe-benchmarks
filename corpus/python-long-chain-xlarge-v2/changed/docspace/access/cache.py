"""Remembers folder roles, which are slow to work out and rarely change."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from docspace.access.changes import EVERYONE, AccessChanges
from docspace.access.roles import Role


@dataclass(frozen=True, slots=True)
class Decision:
    """A remembered answer; a role of None means no access."""

    role: Role | None


class DecisionCache:
    """Answers by person and folder, for the one process that serves the workspace.

    Each is kept with the holders whose shares it was worked out from. The cache starts again
    from empty after a number of answers, which keeps its memory bounded.
    """

    def __init__(self, changes: AccessChanges, limit: int = 50_000) -> None:
        self._answers: dict[tuple[str, str], Decision] = {}
        self._based_on: dict[str, set[tuple[str, str]]] = {}
        self._added = 0
        self._limit = limit
        changes.subscribe(self.drop)

    def recall(self, user_id: str, folder_id: str) -> Decision | None:
        return self._answers.get((user_id, folder_id))

    def remember(
        self, user_id: str, folder_id: str, role: Role | None, holders: Iterable[str]
    ) -> None:
        if self._added >= self._limit:
            self.clear()
        self._added += 1
        self._answers[user_id, folder_id] = Decision(role)
        for holder in holders:
            self._based_on.setdefault(holder, set()).add((user_id, folder_id))

    def drop(self, subject: str) -> None:
        if subject == EVERYONE:
            self.clear()
            return
        for answer in self._based_on.pop(subject, ()):
            self._answers.pop(answer, None)

    def clear(self) -> None:
        self._answers.clear()
        self._based_on.clear()
        self._added = 0


def decision_lifetime(*, guest: bool = False) -> int:
    """Recommended client decision lifetime in seconds."""
    if guest:
        return 15
    return 120


def listing_lifetime() -> int:
    """Recommended client folder listing lifetime in seconds."""
    return 300
