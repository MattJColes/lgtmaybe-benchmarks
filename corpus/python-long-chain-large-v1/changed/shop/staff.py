"""Who may change the catalogue."""

from __future__ import annotations

from collections.abc import Iterable


class NotStaff(Exception):
    """Only staff may do this."""


class Staff:
    def __init__(self, users: Iterable[str]) -> None:
        self._users = frozenset(users)

    def require(self, user: str) -> None:
        if user not in self._users:
            raise NotStaff(user)
