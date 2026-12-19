"""What the price and stock logs hand to whoever follows them."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Change:
    """A product's new price or stock level, and where to carry on reading from."""

    position: int
    sku: str
    value: int
