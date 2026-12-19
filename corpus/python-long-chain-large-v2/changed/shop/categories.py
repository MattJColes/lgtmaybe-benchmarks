"""Translates a supplier's categories into the shop's.

Staff keep one line per supplier category, such as ``Garden > Furniture = outdoor``. A
category without a line of its own uses the nearest parent that has one.
"""

from __future__ import annotations

CategoryPath = tuple[str, ...]


def category_path(category: str) -> CategoryPath:
    return tuple(part.strip().casefold() for part in category.split(">"))


class CategoryMap:
    def __init__(self, text: str) -> None:
        self._ours: dict[CategoryPath, str] = {}
        for number, line in enumerate(text.splitlines(), start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            theirs, _, ours = (part.strip() for part in line.rpartition("="))
            if not theirs or not ours:
                raise ValueError(f"category map line {number}: expected 'their category = ours'")
            self._ours[category_path(theirs)] = ours

    def find(self, theirs: str) -> str | None:
        """The shop's category for one of the supplier's, or None if no line covers it."""
        path = category_path(theirs)
        while path:
            if path in self._ours:
                return self._ours[path]
            path = path[:-1]
        return None
