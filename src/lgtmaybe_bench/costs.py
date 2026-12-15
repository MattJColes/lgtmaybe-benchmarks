"""Estimate what a stored run's reviews cost at recorded OpenRouter list prices."""

from __future__ import annotations

import json
import math
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import median
from typing import Any

PRICES_PATH = Path("results") / "prices.json"


@dataclass(frozen=True, slots=True)
class Price:
    recorded: str
    input_per_million: float
    output_per_million: float


@dataclass(frozen=True, slots=True)
class PriceBook:
    """Dated prices per OpenRouter listing, and the listing each unlisted model is priced as."""

    prices: dict[str, tuple[Price, ...]]
    priced_as: dict[str, str]

    def listing(self, model: str) -> str:
        return self.priced_as.get(model, model)

    def price_for(self, model: str, day: str) -> Price | None:
        """The newest price recorded on or before ``day``, else the earliest recorded."""
        entries = self.prices.get(self.listing(model), ())
        if not entries:
            return None
        return next((entry for entry in reversed(entries) if entry.recorded <= day), entries[0])


def _price(listing: str, entry: Any) -> Price:
    try:
        price = Price(
            date.fromisoformat(entry["date"]).isoformat(),
            float(entry["input_per_million"]),
            float(entry["output_per_million"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{PRICES_PATH}: malformed price for {listing}") from error
    if not all(
        math.isfinite(value) and value >= 0
        for value in (price.input_per_million, price.output_per_million)
    ):
        raise ValueError(f"{PRICES_PATH}: malformed price for {listing}")
    return price


def load_prices(root: Path) -> PriceBook:
    path = root / PRICES_PATH
    if not path.exists():
        return PriceBook({}, {})
    data = json.loads(path.read_text(encoding="utf-8"))
    prices = {
        listing: tuple(
            sorted((_price(listing, entry) for entry in entries), key=lambda price: price.recorded)
        )
        for listing, entries in data["prices"].items()
    }
    return PriceBook(prices, dict(data.get("priced_as", {})))


def changed_lines(root: Path, case: str) -> int | None:
    """Added plus deleted lines in a corpus case's diff, or None when the case is not stored."""
    base, changed = (root / "corpus" / case / side for side in ("base", "changed"))
    if not base.is_dir() or not changed.is_dir():
        return None
    # A reader's own diff settings must not change a published figure.
    result = subprocess.run(
        ["git", "-c", "diff.algorithm=myers", "diff", "--no-index", "--no-ext-diff"]
        + ["--no-textconv", "--no-renames", "--numstat", str(base), str(changed)],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode not in (0, 1):  # 1 means the trees differ
        raise RuntimeError(f"git diff failed for corpus case {case}: {result.stderr.strip()}")
    counts = (line.split("\t")[:2] for line in result.stdout.splitlines())
    return sum(int(added) + int(deleted) for added, deleted in counts if added != "-")


def _case_costs(raw: dict[str, Any], price: Price) -> dict[str, float]:
    by_case: dict[str, list[float]] = {}
    for observation in raw["observations"]:
        by_case.setdefault(str(observation["case"]), []).append(
            (
                int(observation["input_tokens"]) * price.input_per_million
                + int(observation["output_tokens"]) * price.output_per_million
            )
            / 1_000_000
        )
    return {case: median(costs) for case, costs in by_case.items()}


def estimate_cost(
    raw: dict[str, Any],
    book: PriceBook,
    *,
    per_lines: bool,
    lines_in: Callable[[str], int | None],
) -> dict[str, Any] | None:
    """Cost per 1,000 changed lines, or of the median case when ``per_lines`` is false."""
    model = str(raw["configuration"]["model"])
    price = book.price_for(model, str(raw["timestamp"])[:10])
    if price is None or not raw.get("observations"):
        return None
    costs = _case_costs(raw, price)
    if per_lines:
        lines = [lines_in(case) for case in costs]
        known = [count for count in lines if count is not None]
        if len(known) != len(lines) or not sum(known):
            return None
        usd = sum(costs.values()) / sum(known) * 1000
    else:
        usd = median(costs.values())
    return {
        "usd": usd,
        "unit": "1k lines" if per_lines else "small PR",
        "listing": book.listing(model),
        "price_date": price.recorded,
    }


def usd_label(value: float) -> str:
    """Dollars to the cent, or to two significant figures below a dollar."""
    if value >= 1 or value == 0:
        return f"${value:.2f}"
    return f"${value:.{1 - math.floor(math.log10(value))}f}"


def best_value(rows: list[tuple[float, float | None]]) -> list[bool]:
    """Whether each (score, cost) row is unbeaten on score and cost by any other row."""
    return [
        cost is not None
        and not any(
            other_cost is not None
            and (
                (other_score >= score and other_cost < cost)
                or (other_score > score and other_cost <= cost)
            )
            for other_score, other_cost in rows
        )
        for score, cost in rows
    ]
