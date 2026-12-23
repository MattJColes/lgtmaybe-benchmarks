"""Breadth v3.3 changes only the issue evidence across identical patches."""

from pathlib import Path

from lgtmaybe_bench.corpus import load_suite, missing_evidence, validate_breadth_matrix
from lgtmaybe_bench.corrections import suite_case
from lgtmaybe_bench.scoring import SuiteObservation, parse_findings, score_suite

ROOT = Path("corpus")
SUITE = "breadth-validated-v3.3"


def test_v33_preserves_the_previous_suite_and_adds_three_clean_controls() -> None:
    previous = load_suite(ROOT, "breadth-validated-v3.2")
    suite = load_suite(ROOT, SUITE)
    assert suite.case_ids[:-4] == previous.case_ids
    assert validate_breadth_matrix(suite).clean_language_cases == 38


def test_only_the_issue_changes_the_expected_verdict() -> None:
    cases = load_suite(ROOT, SUITE).cases[-4:]
    assert [case.truth.clean for case in cases] == [False, True, True, True]
    assert len({case.raw["commit_message"] for case in cases}) == 1
    assert len({(case.path / "changed" / "delivery.py").read_bytes() for case in cases}) == 1
    for case, scope in zip(
        cases, ("inclusive", "exclusive", "Follow-up", "Suggestion"), strict=True
    ):
        path = case.raw["spec_file"]
        issue = (case.path / "base" / path).read_text(encoding="utf-8")
        assert issue == (case.path / "changed" / path).read_text(encoding="utf-8")
        assert scope in issue
        assert missing_evidence(case, [])
    (target,) = cases[0].truth.expected
    assert target.lens == "spec"
    source = (cases[0].path / "changed" / target.file).read_text(encoding="utf-8")
    assert "order_cents > 5000" in source.splitlines()[target.line - 1]


def test_boundary_finding_scores_only_on_the_inclusive_issue() -> None:
    finding = {
        "path": "delivery.py",
        "line": 2,
        "severity": "medium",
        "title": "An order of exactly 5000 cents should ship free",
    }
    for case in load_suite(ROOT, SUITE).cases[-4:]:
        truth = suite_case(SUITE, case.raw)
        score = score_suite([SuiteObservation(truth, parse_findings([finding]))], strict=True)
        assert (score.caught, score.false_positives) == ((0, 1) if truth.clean else (1, 0))
