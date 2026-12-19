"""Tells the rest of the service that somebody's access may have changed."""

from __future__ import annotations

from collections.abc import Callable

EVERYONE = "*"

Listener = Callable[[str], None]


class AccessChanges:
    """Passes each announced subject to every listener, in the order they subscribed."""

    def __init__(self) -> None:
        self._listeners: list[Listener] = []

    def subscribe(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def announce(self, *subjects: str) -> None:
        """Report the people or groups it concerns, or EVERYONE for a change to the folders."""
        for subject in subjects:
            for listener in self._listeners:
                listener(subject)
