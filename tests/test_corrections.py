from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any

import pytest

from lgtmaybe_bench.corrections import (
    CORRECTED_SUITE_ID,
    EXTRA_KEYWORDS,
    UNPLANTED_CYCLES,
    suite_case,
)
from lgtmaybe_bench.scoring import CaseScore, parse_findings, score_case

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
SMALL = "python-cross-file-small-v1"
SWAP = ("inventory/pipeline.py", 10)
LOOKUP = ("orders/pipeline.py", 76)


def _truth(name: str = SMALL) -> Any:
    return json.loads((CORPUS / name / "case.json").read_text())


def _score(
    at: tuple[str, int], title: str, body: str = "", suite: str = CORRECTED_SUITE_ID
) -> CaseScore:
    finding = {"path": at[0], "line": at[1], "severity": "medium", "title": title, "body": body}
    return score_case(suite_case(suite, _truth()), parse_findings([finding]))


@pytest.mark.parametrize(
    ("at", "title"),
    [
        (SWAP, "Pass warehouse before sku to reserve_shipment_stock"),
        (SWAP, "Pass warehouse and SKU in the order reserve_shipment_stock expects"),
        (SWAP, "Pass the warehouse ID before the SKU"),
        (SWAP, "Pass warehouse and SKU in the signature's order"),
        (LOOKUP, "Index rows by id once instead of scanning per update"),
        (LOOKUP, "Index stored queue rows before matching updates"),
        (LOOKUP, "Build an id index instead of rescanning rows per update"),
    ],
)
def test_correct_wording_catches_the_bug(at: tuple[str, int], title: str) -> None:
    score = _score(at, title)

    assert (score.caught, score.false_positives) == (1, 0)


@pytest.mark.parametrize(
    ("at", "title"),
    [
        (SWAP, "Clarify that reserve_shipment_stock only builds a record"),
        (SWAP, "Add tests for reserve_shipment_lines"),
        (SWAP, "Validate warehouse_id and sku before reserving"),
        (LOOKUP, "Document which queue updates are returned and how fields are merged"),
        (LOOKUP, 'Docstring says "each" update is paired, but unmatched updates are dropped'),
        (LOOKUP, "Add test for match_queue_updates with missing row"),
        (LOOKUP, "Collapse find_queue's loop into a single next() expression"),
    ],
)
def test_other_comments_on_the_same_lines_stay_false_positives(
    at: tuple[str, int], title: str
) -> None:
    score = _score(at, title)

    assert (score.caught, score.false_positives) == (0, 1)


def test_naming_an_unplanted_cycle_is_neutral() -> None:
    score = _score(("billing/pipeline.py", 2), "Break the new billing/orders import cycle")

    assert (score.caught, score.false_positives, score.precision) == (0, 0, 1.0)


@pytest.mark.parametrize(
    ("at", "title", "body"),
    [
        (("billing/pipeline.py", 60), "Break the billing/orders import cycle", ""),
        (("billing/pipeline.py", 2), "Remove the unused import", "It may hide a cycle."),
    ],
)
def test_cycle_neutrality_needs_the_import_and_the_title(
    at: tuple[str, int], title: str, body: str
) -> None:
    assert _score(at, title, body).false_positives == 1


def test_other_suites_are_not_corrected() -> None:
    title = "Pass warehouse before sku to reserve_shipment_stock"

    assert _score(SWAP, title, suite="long-horizon-validated-v2").false_positives == 1


def test_every_extra_keyword_belongs_to_a_planted_bug() -> None:
    labels = {entry["label"].split(" @ ")[0] for entry in _truth()["expected"]}

    assert set(EXTRA_KEYWORDS) <= labels


def _module_imports(root: Path) -> dict[str, dict[str, set[int]]]:
    """Each module file's imports of other case modules, as target file to line numbers."""
    files = {str(path.relative_to(root)) for path in root.rglob("*.py")}
    imports: dict[str, dict[str, set[int]]] = {file: {} for file in files}
    for file in files:
        for node in ast.walk(ast.parse((root / file).read_text())):
            if isinstance(node, ast.ImportFrom) and node.module:
                target = node.module.replace(".", "/") + ".py"
                if target in files:
                    imports[file].setdefault(target, set()).add(node.lineno)
    return imports


def _reaches(imports: dict[str, dict[str, set[int]]], start: str, goal: str) -> bool:
    seen: set[str] = set()
    queue = [start]
    while queue:
        file = queue.pop()
        if file == goal:
            return True
        if file not in seen:
            seen.add(file)
            queue.extend(imports[file])
    return False


@pytest.mark.parametrize("size", ["small", "medium", "large", "xlarge", "clean-large"])
def test_neutral_cycles_are_exactly_the_real_ones(size: str) -> None:
    name = f"python-cross-file-{size}-v1"
    imports = _module_imports(CORPUS / name / "changed")

    in_cycle = {
        (file, line)
        for file, targets in imports.items()
        for target, lines in targets.items()
        if _reaches(imports, target, file)
        for line in lines
    }

    assert set(UNPLANTED_CYCLES.get(name, ())) == in_cycle


def _coverage_score(size: str, lens: str, title: str, body: str = "") -> CaseScore:
    truth = _truth(f"python-long-chain-{size}-v2")
    case = suite_case("long-horizon-validated-v4.1", truth)
    target = next(e for e in case.expected if e.lens == lens)
    finding = {
        "path": target.file,
        "line": target.line,
        "severity": "low",
        "title": title,
        "body": body,
    }
    return score_case(case, parse_findings([finding]))


@pytest.mark.parametrize(
    ("size", "title", "body"),
    [
        (
            "small",
            "Replace smoke test",
            "The test checks for a positive value, not the correct value (30).",
        ),
        (
            "medium",
            "Test does not verify cancellation notice",
            "It misses the actual values (48 and 24 hours).",
        ),
        ("large", "Assertion is too loose", "The upper bound allows 99 instead of 100."),
        (
            "xlarge",
            "Assert the exact lifetime",
            "The test should require `300`, not just a lower bound.",
        ),
    ],
)
def test_assertion_gaps_accept_expected_numbers_without_units(
    size: str, title: str, body: str
) -> None:
    assert _coverage_score(size, "spec", title, body).caught == 1


@pytest.mark.parametrize(
    ("size", "title"),
    [
        ("small", "Add coverage for enterprise accounts"),
        ("medium", "The new-patient branch is untested (14)"),
        ("medium", "Test the new patient branch"),
        ("large", "No test exercises clearance stock"),
        ("xlarge", "Add test for guest decision lifetime"),
    ],
)
def test_untested_branch_needs_a_coverage_claim(size: str, title: str) -> None:
    assert _coverage_score(size, "tests", title).caught == 1


@pytest.mark.parametrize(
    ("size", "lens", "title"),
    [
        ("small", "tests", "Document the enterprise parameter"),
        ("small", "tests", "Document the enterprise parameter as shown in tests"),
        ("medium", "tests", "Add tests for the 114-day limit"),
        ("xlarge", "tests", "Add tests covering the 150-second limit"),
        ("xlarge", "tests", "Add tests covering a 15.5-second limit"),
        ("medium", "tests", "booking_horizon does not return 14 days for new patients"),
        ("large", "tests", "Clearance stock should cost 25 cents"),
        ("xlarge", "tests", "Guest parameter breaks the spec"),
        ("small", "spec", "Smoke test should require 300 days"),
        ("medium", "spec", "Update docs to say 48 hours"),
        ("large", "spec", "Add more tests"),
        ("xlarge", "spec", "Document the 300-second limit"),
    ],
)
def test_wrong_value_or_unrelated_finding_remains_noise(size: str, lens: str, title: str) -> None:
    score = _coverage_score(size, lens, title)
    assert (score.caught, score.false_positives) == (0, 1)
