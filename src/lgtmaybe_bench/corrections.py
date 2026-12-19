"""Scoring corrections for a suite whose case files and raw results stay unchanged.

A correction may only be made before a suite's first results are published, and applies
to every run on that suite. Later problems need a new version of the case instead.

``long-horizon-validated-v3`` needed two:

- Two catalogue entries listed too few keywords, so correct findings such as "Pass
  warehouse before sku" scored as a miss and a false positive.
- The generator put bugs in modules that then import each other. Those import cycles are
  real but were never planted, so a finding that names one counts in neither precision term.
"""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Any

from lgtmaybe_bench.scoring import CaseTruth, CatalogEntry, parse_case

CORRECTED_SUITE_ID = "long-horizon-validated-v3"

# Catalogue label, without its position suffix, to the keywords it was missing.
EXTRA_KEYWORDS: dict[str, tuple[str, ...]] = {
    "swapped-reservation-arguments": (
        "warehouse before",
        "warehouse id before",
        "warehouse_id before",
        "sku before warehouse",
        "warehouse first",
        "warehouse id first",
        "warehouse_id first",
        "`warehouse_id` first",
        "sku first",
        "`sku` first",
        "sku as the warehouse",
        "reverse order",
        "opposite order",
        "correct order",
        "right order",
        "declared order",
        "defined order",
        "signature order",
        "signature's order",
        "order reserve_shipment_stock expects",
        "order that reserve_shipment_stock expects",
    ),
    "linear-lookup-per-update": (
        "index rows",
        "index queue rows",
        "index stored",
        "index the stored",
        "id index",
        "row index",
    ),
}

CYCLE_KEYWORDS = ("cycle", "circular", "cyclic")

# Case name to the (file, line) of each import that closes an unplanted cycle.
UNPLANTED_CYCLES: dict[str, tuple[tuple[str, int], ...]] = {
    "python-cross-file-small-v1": (
        ("billing/pipeline.py", 2),
        ("billing/pipeline.py", 3),
        ("orders/pipeline.py", 14),
        ("orders/pipeline.py", 73),
        ("inventory/pipeline.py", 2),
        ("inventory/pipeline.py", 3),
        ("shipping/pipeline.py", 31),
        ("shipping/pipeline.py", 98),
    ),
    "python-cross-file-medium-v1": (
        ("billing/pipeline.py", 6),
        ("orders/pipeline.py", 2),
    ),
}


# Some reviewers give the value in parentheses without its unit. A bare number or
# branch keyword can also occur in a docstring request or implementation claim.
_COVERAGE_VALUES = {
    "usage-dispute-window-assertion-too-weak": 30,
    "recurring-notice-assertion-too-weak": 48,
    "manual-review-threshold-assertion-too-weak": 100,
    "folder-listing-lifetime-assertion-too-weak": 300,
    "payment-days-branch-untested": 60,
    "booking-horizon-branch-untested": 14,
    "floor-cents-branch-untested": 25,
    "decision-lifetime-branch-untested": 15,
}
_MISSING_TEST = re.compile(
    r"^test |\b(?:untested|uncovered|coverage|no tests?|missing tests?|lacks? (?:a )?tests?|"
    r"not (?:covered|tested)|(?:add|write|include|needs?) (?:a |an |new |unit )*tests?|"
    r"tests? (?:only|miss|lack|do not|does not|never|fail)|test for)\b"
)
_WEAK_ASSERTION = re.compile(r"\b(?:tests?|testing|assert(?:s|ed|ing|ions?)?)\b")


def _coverage_entry(entry: CatalogEntry) -> CatalogEntry:
    value = _COVERAGE_VALUES.get(entry.label)
    if value is None:
        return entry
    alternatives = "|".join(re.escape(word.casefold()) for word in entry.keywords)
    target = re.compile(rf"(?<!\w)(?<!\d\.)(?:{value}|{alternatives})(?!\w|\.\d)")
    concern = _MISSING_TEST if entry.lens == "tests" else _WEAK_ASSERTION
    return replace(entry, evidence_patterns=(target, concern))


def suite_case(suite: str, ground_truth: Any) -> CaseTruth:
    """Parse stored ground truth, with the corrections that apply to its suite."""
    case = parse_case(ground_truth)
    if suite == "long-horizon-validated-v4.1":
        return replace(case, expected=tuple(map(_coverage_entry, case.expected)))
    if suite != CORRECTED_SUITE_ID:
        return case
    return replace(
        case,
        expected=tuple(
            replace(
                entry,
                keywords=entry.keywords + EXTRA_KEYWORDS.get(entry.label.split(" @ ")[0], ()),
            )
            for entry in case.expected
        ),
        neutral=tuple(
            CatalogEntry(
                label="unplanted-import-cycle",
                lens="architecture",
                file=file,
                line=line,
                keywords=CYCLE_KEYWORDS,
            )
            for file, line in UNPLANTED_CYCLES.get(case.name, ())
        ),
    )
