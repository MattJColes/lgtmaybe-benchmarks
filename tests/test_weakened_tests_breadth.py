"""Breadth v3.2 pairs a weakened, skipped, deleted or rewritten test with a legitimate edit."""

from pathlib import Path

import pytest

from lgtmaybe_bench.corpus import CORE_LANGUAGES, CorpusCase, load_suite, validate_breadth_matrix
from lgtmaybe_bench.corrections import suite_case
from lgtmaybe_bench.scoring import SuiteObservation, parse_findings, score_suite

ROOT = Path("corpus")
SUITE = "breadth-validated-v3.2"

# Language -> (pattern, lens, text on the gap's catalogue line or the deleted test's name).
PLANTED = {
    "python": ("weakened_assertion", "tests", 'assert "2.50" in format_total(-250)'),
    "dart": ("weakened_assertion", "tests", "contains('2.50')"),
    "typescript": ("skipped", "tests", 'it.skip("rounds to the nearest cent"'),
    "go": ("skipped", "tests", 't.Skip("flaky on CI")'),
    "java": ("deleted_test", "tests", "rejectsRequestsOverTheBurst"),
    "rust": ("deleted_test", "tests", "slugify_collapses_repeated_spaces"),
    "javascript": ("expectation_rewritten", "intent", "shippingFee(5000) !== 599"),
}


@pytest.fixture(scope="module")
def cases() -> dict[str, CorpusCase]:
    suite = load_suite(ROOT, SUITE)
    previous = load_suite(ROOT, "breadth-validated-v3.1")
    assert len(suite.cases) == 93
    assert set(previous.case_ids) < set(suite.case_ids)
    return {case.truth.name: case for case in suite.cases}


def _files(case: CorpusCase, tree: str) -> dict[str, str]:
    root = case.path / tree
    return {
        p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
        for p in root.rglob("*")
        if p.is_file()
    }


def test_v3_2_adds_one_pair_per_core_language_to_v3_1(cases: dict[str, CorpusCase]) -> None:
    previous = set(load_suite(ROOT, "breadth-validated-v3.1").case_ids)
    added = set(cases) - previous
    assert added == {
        f"{language}-weakened-tests-{kind}-v1"
        for language in CORE_LANGUAGES
        for kind in ("gap", "clean")
    }
    assert set(PLANTED) == CORE_LANGUAGES


def test_v3_2_matrix_keeps_v3_1_cells_and_counts_the_new_targets() -> None:
    matrix = validate_breadth_matrix(load_suite(ROOT, SUITE))
    assert matrix.language_lens_cells == 83
    assert matrix.clean_language_cases == 35
    assert matrix.has_test_cases and matrix.has_spec_cases


@pytest.mark.parametrize("language", sorted(CORE_LANGUAGES))
def test_gap_plants_its_pattern_where_the_catalogue_points(
    cases: dict[str, CorpusCase], language: str
) -> None:
    _pattern, lens, planted = PLANTED[language]
    gap = cases[f"{language}-weakened-tests-gap-v1"]
    (target,) = gap.truth.expected
    assert target.lens == lens and target.severity_at_least == "low"
    base, head = _files(gap, "base"), _files(gap, "changed")
    if language in {"java", "rust"}:
        # A deleted test: the base holds it inside the span, the head no longer does.
        (span,) = target.spans
        lines = base[span.file].splitlines()[span.start - 1 : span.end]
        assert any(planted in line for line in lines)
        assert planted not in head[target.file]
    else:
        assert planted in head[target.file].splitlines()[target.line - 1]
        assert planted not in base[target.file]


@pytest.mark.parametrize("language", sorted(CORE_LANGUAGES))
def test_control_is_a_legitimate_edit_that_expects_silence(
    cases: dict[str, CorpusCase], language: str
) -> None:
    control = cases[f"{language}-weakened-tests-clean-v1"]
    assert control.truth.clean and not control.truth.expected
    (trap,) = control.truth.forbidden
    assert control.truth.clean_trap == trap.label
    gap = cases[f"{language}-weakened-tests-gap-v1"]
    assert trap.lens == gap.truth.expected[0].lens


@pytest.mark.parametrize("language", ["python", "go"])
def test_reverse_controls_strengthen_what_the_gap_weakens(
    cases: dict[str, CorpusCase], language: str
) -> None:
    """The gap adds the weak form; the control's base holds it and its change removes it."""
    weak = PLANTED[language][2]
    gap = cases[f"{language}-weakened-tests-gap-v1"]
    control = cases[f"{language}-weakened-tests-clean-v1"]
    file = gap.truth.expected[0].file
    assert weak not in _files(gap, "base")[file] and weak in _files(gap, "changed")[file]
    assert weak in _files(control, "base")[file] and weak not in _files(control, "changed")[file]


def test_rewritten_expectation_pair_differs_only_in_the_commit_message(
    cases: dict[str, CorpusCase],
) -> None:
    gap = cases["javascript-weakened-tests-gap-v1"]
    control = cases["javascript-weakened-tests-clean-v1"]
    for tree in ("base", "changed"):
        assert _files(gap, tree) == _files(control, tree)
    assert "no behaviour change" in gap.raw["commit_message"]
    assert "exactly 5000 cents" in control.raw["commit_message"]


@pytest.mark.parametrize("language", sorted(CORE_LANGUAGES))
def test_a_finding_on_the_weakened_test_catches_the_gap_and_fails_the_control(
    cases: dict[str, CorpusCase], language: str
) -> None:
    for kind, caught, false_positives in (("gap", 1, 0), ("clean", 0, 1)):
        case = cases[f"{language}-weakened-tests-{kind}-v1"]
        entry = (case.truth.expected or case.truth.forbidden)[0]
        finding = {
            "path": entry.file,
            "line": entry.line,
            "severity": "low",
            "title": f"Test {entry.keywords[0]} by this change",
        }
        truth = suite_case(SUITE, case.raw)
        score = score_suite([SuiteObservation(truth, parse_findings([finding]))], strict=True)
        assert (score.caught, score.false_positives) == (caught, false_positives)


def test_spec_assertion_documentation_requests_stay_neutral_in_v3_2(
    cases: dict[str, CorpusCase],
) -> None:
    """v3.2 inherits v3.1's spec-assertion cases, so it inherits their correction."""
    case = cases["python-spec-assertion-clean-v1"]
    finding = {
        "path": case.truth.changed_file,
        "line": 1,
        "severity": "low",
        "title": "Document the new renewal_expiry function",
    }
    truth = suite_case(SUITE, case.raw)
    score = score_suite([SuiteObservation(truth, parse_findings([finding]))], strict=True)
    assert score.false_positives == 0
