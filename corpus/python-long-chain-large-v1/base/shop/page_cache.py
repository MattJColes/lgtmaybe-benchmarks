"""Keeps rendered pages until something they show changes."""

from __future__ import annotations

from collections.abc import Callable


class PageCache:
    def __init__(self) -> None:
        self._pages: dict[str, str] = {}

    def fetch(self, key: str, render: Callable[[], str]) -> str:
        if key not in self._pages:
            self._pages[key] = render()
        return self._pages[key]

    def drop(self, *keys: str) -> None:
        for key in keys:
            self._pages.pop(key, None)
