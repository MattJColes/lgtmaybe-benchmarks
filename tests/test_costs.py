from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from lgtmaybe_bench.costs import (
    PriceBook,
    best_value,
    changed_lines,
    estimate_cost,
    load_prices,
    usd_label,
)


def _book(tmp_path: Path, data: dict[str, Any]) -> PriceBook:
    (tmp_path / "results").mkdir(exist_ok=True)
    (tmp_path / "results" / "prices.json").write_text(json.dumps(data), encoding="utf-8")
    return load_prices(tmp_path)


def _entry(day: str, input_price: object, output_price: object) -> dict[str, object]:
    return {"date": day, "input_per_million": input_price, "output_per_million": output_price}


def _run(model: str, cases: dict[str, list[tuple[int, int]]]) -> dict[str, Any]:
    return {
        "timestamp": "2026-12-15T05:00:00Z",
        "configuration": {"model": model},
        "observations": [
            {"case": case, "input_tokens": tokens[0], "output_tokens": tokens[1]}
            for case, repeats in cases.items()
            for tokens in repeats
        ],
    }


@pytest.mark.parametrize(
    ("day", "expected"), [("2026-11-30", 1.0), ("2026-12-10", 1.0), ("2026-12-15", 2.0)]
)
def test_a_run_uses_the_price_in_force_on_its_day(
    tmp_path: Path, day: str, expected: float
) -> None:
    book = _book(
        tmp_path,
        {"prices": {"m": [_entry("2026-12-12", 2, 2), _entry("2026-12-01", 1, 1)]}},
    )

    price = book.price_for("m", day)

    assert price is not None and price.input_per_million == expected


@pytest.mark.parametrize(
    "entry",
    [_entry("yesterday", 1, 1), _entry("2026-12-01", -1, 1), _entry("2026-12-01", "nan", 1), {}],
)
def test_malformed_prices_are_rejected(tmp_path: Path, entry: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="malformed price for m"):
        _book(tmp_path, {"prices": {"m": [entry]}})


def test_small_pr_cost_is_the_median_case_of_median_repeats(tmp_path: Path) -> None:
    book = _book(tmp_path, {"prices": {"m": [_entry("2026-12-01", 1, 10)]}})
    run = _run(
        "m",
        {
            "a": [(1_000_000, 0), (3_000_000, 0), (2_000_000, 0)],
            "b": [(0, 1_000_000)],
            "c": [(4_000_000, 100_000)],
        },
    )

    cost = estimate_cost(run, book, per_lines=False, lines_in=lambda case: None)

    assert cost is not None
    assert (cost["usd"], cost["unit"]) == (5.0, "small PR")


def test_line_cost_divides_total_cost_by_total_lines(tmp_path: Path) -> None:
    book = _book(tmp_path, {"prices": {"m": [_entry("2026-12-01", 1, 1)]}})
    run = _run("m", {"a": [(1_000_000, 0)], "b": [(2_000_000, 0)]})

    cost = estimate_cost(run, book, per_lines=True, lines_in={"a": 500, "b": 1500}.get)

    assert cost is not None
    assert (cost["usd"], cost["unit"]) == (1.5, "1k lines")


def test_self_hosted_model_borrows_a_named_listing(tmp_path: Path) -> None:
    book = _book(
        tmp_path,
        {"priced_as": {"me/build": "m"}, "prices": {"m": [_entry("2026-12-01", 1, 1)]}},
    )

    cost = estimate_cost(
        _run("me/build", {"a": [(1_000_000, 0)]}), book, per_lines=False, lines_in=lambda _: None
    )

    assert cost == {
        "usd": 1.0,
        "unit": "small PR",
        "listing": "m",
        "price_date": "2026-12-01",
    }


def test_cost_is_unknown_without_a_price_or_a_line_count(tmp_path: Path) -> None:
    run = _run("m", {"a": [(1, 1)]})
    priced = _book(tmp_path, {"prices": {"m": [_entry("2026-12-01", 1, 1)]}})

    assert estimate_cost(run, PriceBook({}, {}), per_lines=False, lines_in=lambda _: 1) is None
    assert estimate_cost(run, priced, per_lines=True, lines_in=lambda _: None) is None


def test_changed_lines_counts_additions_and_deletions(tmp_path: Path) -> None:
    for side, files in {
        "base": {"a.py": "one\ntwo\n", "gone.py": "x\n"},
        "changed": {"a.py": "one\n2\n", "new.py": "y\nz\n"},
    }.items():
        directory = tmp_path / "corpus" / "case" / side
        directory.mkdir(parents=True)
        for name, content in files.items():
            (directory / name).write_text(content, encoding="utf-8")

    assert changed_lines(tmp_path, "case") == 5
    assert changed_lines(tmp_path, "missing") is None


def test_best_value_keeps_only_unbeaten_runs() -> None:
    rows = [(0.9, 3.0), (0.8, 1.0), (0.8, 2.0), (0.7, 1.0), (0.95, None), (0.8, 1.0)]

    assert best_value(rows) == [True, True, False, False, False, True]


@pytest.mark.parametrize(
    ("value", "label"), [(6.854, "$6.85"), (0.105, "$0.10"), (0.0021, "$0.0021"), (0.0, "$0.00")]
)
def test_usd_label(value: float, label: str) -> None:
    assert usd_label(value) == label
