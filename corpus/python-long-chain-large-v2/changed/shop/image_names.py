"""Names for pictures copied from suppliers."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import unquote


class UnusableName(ValueError):
    """A picture's name cannot be shown to staff."""


@dataclass(frozen=True, slots=True)
class Picture:
    """A picture by the name in the supplier's feed, which is also the end of its address."""

    name: str

    @property
    def file(self) -> str:
        """The name staff see: "oak%20chair.jpg" becomes "oak chair.jpg"."""
        try:
            shown = unquote(self.name, errors="strict")
        except UnicodeDecodeError as error:
            raise UnusableName(self.name) from error
        if not shown.isprintable():
            raise UnusableName(self.name)
        return shown
