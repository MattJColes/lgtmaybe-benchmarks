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
