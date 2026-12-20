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


def _report(path: str, line: int, title: str, body: str = "") -> dict[str, Any]:
    return dict(path=path, line=line, title=title, body=body, severity="low")


@pytest.mark.parametrize(
    ("size", "file", "line", "value"),
    [
        ("small", "billing/accounting.py", 10, 30),
        ("medium", "clinic/advance.py", 11, 48),
        ("large", "shop/adjustments.py", 11, 100),
        ("xlarge", "docspace/access/cache.py", 66, 300),
    ],
)
def test_only_a_credited_assertion_can_neutralise_its_implementation_repeat(
    size: str, file: str, line: int, value: int
) -> None:
    case = suite_case("long-horizon-validated-v4.1", _truth(f"python-long-chain-{size}-v2"))
    gap = next(e for e in case.expected if e.lens == "spec")
    title = f"The test does not verify the exact value ({value})"
    misplaced = _report(file, line, title)
    correct = _report(gap.file, gap.line, title)
    for reports in [[misplaced, correct], [correct, misplaced]]:
        score = score_case(case, parse_findings(reports), count_duplicates=False)
        assert (score.caught, score.duplicates, score.false_positives) == (1, 1, 0)
    for reports in [
        [misplaced],
        [correct, _report(file, line, "Document the tests for " + str(value))],
        [correct, _report(file, line - 4, title)],
        [correct, _report(file, line, "Test misses exact value 999")],
    ]:
        assert (
            score_case(case, parse_findings(reports), count_duplicates=False).false_positives == 1
        )


@pytest.mark.parametrize(
    ("size", "file", "line", "claim"),
    [
        ("small", "billing/collector.py", 36, "An unknown meter raises KeyError during conversion"),
        ("small", "billing/rating.py", 16, "Simplify overage with a single dict comprehension"),
        (
            "small",
            "billing/rollups.py",
            56,
            "Avoid redundant iteration in account_units over saved rows",
        ),
        ("small", "billing/invoices.py", 56, "Add direct tests for usage_lines"),
        (
            "medium",
            "clinic/availability.py",
            38,
            "Cache invalidation clears all remembered results",
        ),
        (
            "medium",
            "clinic/reminders.py",
            49,
            "Filter upcoming visits earlier in the reminder window",
        ),
    ],
)
def test_incidental_claims_are_scoped_to_case_location_and_evidence(
    size: str, file: str, line: int, claim: str
) -> None:
    truth = _truth(f"python-long-chain-{size}-v2")
    case = suite_case("long-horizon-validated-v4.1", truth)
    report = _report(file, line, claim)
    score = score_case(case, parse_findings([report]))
    assert (score.caught, score.false_positives, score.adjudicable) == (0, 0, 0)
    for wrong in [
        dict(report, line=1),
        dict(report, path="other.py"),
        dict(report, title="Fix a crash"),
    ]:
        assert score_case(case, parse_findings([wrong])).false_positives == 1
    old = suite_case("long-horizon-validated-v4", truth)
    assert score_case(old, parse_findings([report])).false_positives == 1


def test_location_and_topic_alone_do_not_excuse_an_unrelated_claim() -> None:
    case = suite_case("long-horizon-validated-v4.1", _truth("python-long-chain-small-v2"))
    reports = [
        _report("billing/collector.py", 36, "An invalid meter silently becomes zero"),
        _report("billing/collector.py", 36, "Meter lookup raises KeyError on valid data"),
        _report("billing/rollups.py", 53, "account_units loses rows"),
        _report("billing/invoices.py", 56, "usage_lines should return a dict"),
    ]
    assert score_case(case, parse_findings(reports)).false_positives == len(reports)


def test_repeat_can_name_the_weak_assertion_in_the_body() -> None:
    case = suite_case("long-horizon-validated-v4.1", _truth("python-long-chain-medium-v2"))
    reported = [
        _report("clinic/advance.py", 11, "Weak recurring notice", "Test doesn't verify 48 hours."),
        _report("tests/test_policy.py", 7, "Missing assertion", "It must check exactly 48 hours."),
    ]
    score = score_case(case, parse_findings(reported), count_duplicates=False)
    assert (score.caught, score.duplicates, score.false_positives) == (1, 1, 0)


@pytest.mark.parametrize(
    ("size", "path", "line", "valid", "unrelated"),
    [
        (
            "small",
            "billing/plans.py",
            60,
            "PriceBook reuses a cached price across accounts with different negotiated rates",
            "Validate negotiated_cents keys before merging account rates",
        ),
        (
            "small",
            "billing/rating.py",
            18,
            "None means unlimited but overage bills all usage",
            "An unknown meter raises KeyError. The default to 0 is correct",
        ),
        (
            "large",
            "shop/feeds/rows.py",
            61,
            "JPY costs are 100 times too low after conversion",
            "Check MINOR_DIGITS before converting unknown currencies",
        ),
        (
            "medium",
            "clinic/catalogue.py",
            17,
            "Waitlist compares slots to minutes and accepts too short a gap",
            "Rename length to document slots rather than duration in minutes",
        ),
        (
            "medium",
            "clinic/availability.py",
            46,
            "The cache key ignores patient access needs and reuses incompatible openings",
            "Cache key includes kind_id. Clear it less frequently",
        ),
        (
            "medium",
            "clinic/waitlist.py",
            62,
            "claim pops the entry before booking succeeds, losing the patient's place on failure",
            "Leaving the queue removes the entry but leaves the offer",
        ),
        (
            "medium",
            "clinic/api.py",
            185,
            "Booking fails after claim removes the entry from the waitlist",
            "Log when booking fails during offer acceptance",
        ),
    ],
)
def test_implementation_evidence(
    size: str, path: str, line: int, valid: str, unrelated: str
) -> None:
    truth = _truth(f"python-long-chain-{size}-v2")
    case = suite_case("long-horizon-validated-v4.1", truth)
    findings = parse_findings([_report(path, line, text) for text in (unrelated, valid, valid)])
    result = score_case(case, findings, count_duplicates=False)
    assert (result.caught, result.false_positives, result.duplicates) == (1, 1, 1)
    assert score_case(case, findings[:1]).caught == 0
    assert score_case(case, parse_findings([_report(path, 1, valid)])).caught == 0


def test_yen_input_precision_is_not_a_conversion_error() -> None:
    truth = _truth("python-long-chain-large-v2")
    findings = parse_findings(
        [
            _report(
                "shop/feeds/rows.py",
                61,
                "Reject fractional JPY before passing zero-decimal amounts to to_minor",
            )
        ]
    )
    assert (
        score_case(suite_case("long-horizon-validated-v4.1", truth), findings).false_positives == 1
    )
    assert score_case(suite_case("long-horizon-validated-v4", truth), findings).caught == 1


@pytest.mark.parametrize(
    ("size", "path", "line", "claim"),
    [
        (
            "medium",
            "clinic/waitlist.py",
            62,
            "Removing a queue entry after booking succeeds needs an audit log",
        ),
        (
            "medium",
            "clinic/availability.py",
            46,
            "Share the cache to avoid repeated access to the same opening",
        ),
        ("small", "billing/rating.py", 18, "Handle None in overage to avoid a TypeError"),
        ("small", "billing/plans.py", 60, "Validate negotiated rates before caching them"),
        (
            "large",
            "shop/feeds/rows.py",
            61,
            "JPY cannot have two decimal places, reject it earlier",
        ),
    ],
)
def test_related_terms_do_not_prove_failure(size: str, path: str, line: int, claim: str) -> None:
    case = suite_case("long-horizon-validated-v4.1", _truth(f"python-long-chain-{size}-v2"))
    assert score_case(case, parse_findings([_report(path, line, claim)])).false_positives == 1


SPEC_ASSERTION_PAIRS = [
    f"{language}-spec-assertion-{kind}-v1"
    for language in ("python", "go", "java", "javascript", "typescript", "rust", "dart")
    for kind in ("gap", "clean")
]


def _breadth(name: str, title: str, suite: str = "breadth-validated-v3.1", line: int = 1) -> Any:
    from lgtmaybe_bench.scoring import SuiteObservation, score_suite

    truth = _truth(name)
    finding = {"path": truth["changed_file"], "line": line, "severity": "low", "title": title}
    observation = SuiteObservation(suite_case(suite, truth), parse_findings([finding]))
    return score_suite([observation], strict=True)


@pytest.mark.parametrize("name", SPEC_ASSERTION_PAIRS)
@pytest.mark.parametrize(
    "title",
    [
        "Restore the module docstring and document renewal_expiry",
        "Add a doc comment to the exported RenewalExpiry function",
        "Document the unit of the day parameter in renewalExpiry",
    ],
)
def test_asking_to_document_the_new_function_is_neutral(name: str, title: str) -> None:
    """The change deletes the file's only comment, so asking for one is not wrong."""
    score = _breadth(name, title)
    assert score.false_positives == 0
    assert score.clean_pass_rate == 1.0


@pytest.mark.parametrize("name", ["python-spec-assertion-clean-v1", "go-spec-assertion-gap-v1"])
def test_other_claims_on_the_new_function_stay_false_positives(name: str) -> None:
    assert _breadth(name, "Guard renewal_expiry against integer overflow").false_positives == 1


def test_documentation_neutrality_is_limited_to_breadth_v3_1() -> None:
    title = "Document the new renewal_expiry function"
    score = _breadth("python-spec-assertion-clean-v1", title, "breadth-validated-v3")
    assert score.false_positives == 1
