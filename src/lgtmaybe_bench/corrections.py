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

from lgtmaybe_bench.scoring import CaseTruth, CatalogEntry, IncidentalFinding, Span, parse_case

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


# Require the failure mechanism as well as the subject. A currency validation
# error, for example, can mention JPY on the exact line that converts a price.
_IMPLEMENTATION_EVIDENCE = {
    "negotiated-price-shared-between-accounts": (
        r"cach|memoiz|memois|same key|reuse|shared price",
        r"negotiat|unit_cents|different rates|across accounts|another account|per.account",
        r"key|omit|stale|wrong|incorrect|different|reus|shar|another|across|leak|colli",
    ),
    "unlimited-meter-charged-in-full": (
        r"unlimited|unmetered|no limit|not limit|without an allowance|\bnone\b",
        r"bill|charg|pay for|default.{0,16}(?:zero|\b0\b)|full usage|as zero",
    ),
    "yen-cost-converted-as-if-it-had-pence": (
        r"\bjpy\b|\byen\b|zero.decimal|whole units?|minor_digits|no decimals",
        r"100\s*(?:x|×|times|fold)|factor of (?:a hundred|100)|hundredth|pence|pennies|"
        r"(?:assum|treat|convert|scal).{0,35}two.decimal|divide.{0,10}100|"
        r"underpric|overpric|wrong scale|major units?",
    ),
    "waitlist-compares-slots-with-minutes": (
        r"slots?|unit mismatch|different units?|wrong units?",
        r"minutes?|too short|too long|unit mismatch|different units?|wrong units?",
        r"compar|next_for|opening|entry\.size|fit|too short|too long",
    ),
    "open-times-shared-despite-access-needs": (
        r"cach|\bkey\b|reus|shar",
        r"features|access (?:needs?|requirements?)|patient.access|step.free|"
        r"wheelchair|different patient",
        r"omit|ignor|miss|without|not include|reus|shar|same key|only|exclude",
    ),
    "refused-offer-loses-waitlist-place": (
        r"claim|waitlist|queue|entry|offer",
        r"\bbook(?:ing|ed|s)?\b|desk\.book|visit.{0,30}(?:sav|fail)",
        r"pop|remov|delet|los[et]|losing|rollback|roll back|restore|gone",
        r"before|fail|rais|exception|reject|refus|rollback|roll back|without restor",
    ),
}

_SUPPORTING_SPANS = {
    "open-times-shared-despite-access-needs": (Span("clinic/availability.py", 46, 53),),
    "refused-offer-loses-waitlist-place": (
        Span("clinic/api.py", 185, 187),
        Span("clinic/waitlist.py", 62, 62),
    ),
}


def _correct_entry(entry: CatalogEntry) -> CatalogEntry:
    if patterns := _IMPLEMENTATION_EVIDENCE.get(entry.label):
        return replace(
            entry,
            spans=entry.spans + _SUPPORTING_SPANS.get(entry.label, ()),
            evidence_patterns=tuple(map(re.compile, patterns)),
        )
    return _coverage_entry(entry)


# Only the implementation of the function whose assertion was already caught.
_ASSERTED_FUNCTIONS = {
    "usage-dispute-window-assertion-too-weak": Span("billing/accounting.py", 10, 11),
    "recurring-notice-assertion-too-weak": Span("clinic/advance.py", 11, 14),
    "manual-review-threshold-assertion-too-weak": Span("shop/adjustments.py", 10, 11),
    "folder-listing-lifetime-assertion-too-weak": Span("docspace/access/cache.py", 66, 68),
}

# These are observable properties of the fixture, outside its planted defects.
# Require both the subject and a specific concern, never a category alone.
_INCIDENTAL = {
    "python-long-chain-small-v2": (
        IncidentalFinding(
            Span("billing/collector.py", 31, 36),
            (r"\bmeter\b", r"\bkeyerror\b", r"unknown|invalid|validat|not a known"),
        ),
        IncidentalFinding(
            Span("billing/rating.py", 16, 19),
            (r"\boverage\b", r"single (?:dict(?:ionary)? )?comprehension"),
        ),
        IncidentalFinding(
            Span("billing/rollups.py", 53, 56),
            (
                r"account_units",
                r"\brows\b",
                r"redundant iteration|double[ -]iteration|iterates? .*twice",
            ),
        ),
        IncidentalFinding(
            Span("billing/invoices.py", 56, 63),
            (r"usage_lines", r"direct(?:ly)? test|test .*directly"),
        ),
    ),
    "python-long-chain-medium-v2": (
        IncidentalFinding(
            Span("clinic/availability.py", 38, 40),
            (r"\bcache\b", r"clear(?:s|ing)? (?:all|the entire)", r"remembered|selective"),
        ),
        IncidentalFinding(
            Span("clinic/reminders.py", 49, 58),
            (r"upcoming visits", r"reminder window", r"filter|due soon"),
        ),
    ),
}


def _incidental_findings(case: CaseTruth) -> tuple[IncidentalFinding, ...]:
    repeats = tuple(
        IncidentalFinding(
            _ASSERTED_FUNCTIONS[entry.label],
            (
                _WEAK_ASSERTION.pattern,
                rf"(?<!\w)(?<!\d\.){_COVERAGE_VALUES[entry.label]}(?!\w|\.\d)",
                r"only (?:assert|check)|does(?: not|n't) verify|weak assertion|"
                r"misses (?:the )?exact|smoke test|too loose",
            ),
            duplicate_of=entry.label,
        )
        for entry in case.expected
        if entry.label in _ASSERTED_FUNCTIONS
    )
    return _INCIDENTAL.get(case.name, ()) + repeats


# Each breadth v3.1 spec-assertion change deletes its file's only comment and adds an
# undocumented public function, so asking for documentation there is reasonable.
_SPEC_ASSERTION_CASE = re.compile(r"-spec-assertion-(?:gap|clean)-v1$")
_DOCUMENTATION_REQUEST = re.compile(r"doc|comment")


def _breadth_v3_1_case(case: CaseTruth) -> CaseTruth:
    if not _SPEC_ASSERTION_CASE.search(case.name):
        return case
    request = CatalogEntry(
        label="undocumented-new-function",
        lens="documentation",
        file=case.changed_file,
        line=1,
        keywords=(),
        spans=(Span(case.changed_file, 1, 10**6),),
        evidence_patterns=(_DOCUMENTATION_REQUEST,),
    )
    return replace(case, neutral=case.neutral + (request,))


def suite_case(suite: str, ground_truth: Any) -> CaseTruth:
    """Parse stored ground truth, with the corrections that apply to its suite."""
    case = parse_case(ground_truth)
    if suite in {"breadth-validated-v3.1", "breadth-validated-v3.2", "breadth-validated-v3.3"}:
        # v3.2 and v3.3 carry v3.1's spec-assertion cases unchanged, so their correction too.
        return _breadth_v3_1_case(case)
    if suite == "long-horizon-validated-v4.1":
        return replace(
            case,
            expected=tuple(map(_correct_entry, case.expected)),
            incidental=_incidental_findings(case),
        )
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
