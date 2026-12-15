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


def suite_case(suite: str, ground_truth: Any) -> CaseTruth:
    """Parse stored ground truth, with the corrections that apply to its suite."""
    case = parse_case(ground_truth)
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
