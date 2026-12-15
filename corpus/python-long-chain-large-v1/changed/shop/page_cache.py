"""Keeps rendered pages until something they show changes."""

from __future__ import annotations

from collections.abc import Callable, Iterable


class PageCache:
    """Rendered pages, each filed under the tags it was stored with."""

    def __init__(self) -> None:
        self._pages: dict[str, str] = {}
        self._tagged: dict[str, set[str]] = {}

    def fetch(self, key: str, tags: Iterable[str], render: Callable[[], str]) -> str:
        """Return the stored page, or render and store it. tags are the names drop() finds it by."""
        if key not in self._pages:
            self._pages[key] = render()
            for tag in tags:
                self._tagged.setdefault(tag, set()).add(key)
        return self._pages[key]

    def drop(self, tags: Iterable[str]) -> None:
        """Forget the pages filed under any of the tags."""
        for tag in tags:
            for key in self._tagged.pop(tag, set()):
                self._pages.pop(key, None)

    def clear(self) -> None:
        self._pages.clear()
        self._tagged.clear()
