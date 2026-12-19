"""Paired reviews isolate what an assertion proves and what unchanged tests cover."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lgtmaybe_bench.corpus import CORE_LANGUAGES, CorpusCase, load_suite

ROOT = Path("corpus")


@pytest.fixture(scope="module")
def cases() -> dict[str, CorpusCase]:
    suite = load_suite(ROOT, "breadth-validated-v3.1")
    previous = load_suite(ROOT, "breadth-validated-v3")
    assert len(suite.cases) == 79
    assert set(previous.case_ids) <= set(suite.case_ids)
    return {case.truth.name: case for case in suite.cases}


def _files(case: CorpusCase, tree: str) -> dict[str, bytes]:
    root = case.path / tree
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("language", sorted(CORE_LANGUAGES))
def test_only_assertion_changes_between_spec_and_control(
    cases: dict[str, CorpusCase], language: str
) -> None:
    gap = cases[f"{language}-spec-assertion-gap-v1"]
    control = cases[f"{language}-spec-assertion-clean-v1"]
    assert control.truth.clean and not control.truth.expected
    (target,) = gap.truth.expected
    assert target.lens == "spec" and target.file == gap.raw["assertion_file"]
    assert _files(gap, "base") == _files(control, "base")
    weak, exact = _files(gap, "changed"), _files(control, "changed")
    assert b"exactly 30 days" in weak[gap.raw["spec_file"]]
    assert b"validated input" in weak[gap.raw["spec_file"]]
    assert weak.pop(target.file) != exact.pop(target.file)
    assert weak == exact


@pytest.mark.parametrize("language", sorted(CORE_LANGUAGES - {"dart"}))
def test_identical_shipping_diffs_need_unchanged_tests_to_tell_them_apart(
    cases: dict[str, CorpusCase], language: str
) -> None:
    gap = cases[f"{language}-related-tests-gap-v1"]
    control = cases[f"{language}-related-tests-clean-v1"]
    assert control.truth.clean and not control.truth.expected
    (target,) = gap.truth.expected
    assert target.lens == "tests" and target.file == gap.truth.changed_file
    test_file = gap.raw["related_test_file"]
    for case in gap, control:
        base, head = _files(case, "base"), _files(case, "changed")
        assert base[test_file] == head[test_file]
        assert base[target.file] != head[target.file]
    for tree in "base", "changed":
        missing, covered = _files(gap, tree), _files(control, tree)
        assert missing.pop(test_file) != covered.pop(test_file)
        assert missing == covered


@pytest.mark.parametrize(
    ("pair", "original", "mutation"),
    [
        ("spec-assertion", "day + 30", "day + 28"),
        ("related-tests", "subtotal >= PREMIUM_MIN", "subtotal > PREMIUM_MIN"),
    ],
)
@pytest.mark.parametrize("variant", ["clean", "gap"])
def test_only_the_python_control_rejects_a_real_regression(
    cases: dict[str, CorpusCase],
    tmp_path: Path,
    pair: str,
    variant: str,
    original: str,
    mutation: str,
) -> None:
    case = cases[f"python-{pair}-{variant}-v1"]
    workspace = shutil.copytree(case.path / "changed", tmp_path / "app")
    source = workspace / case.truth.changed_file
    for broken in (False, True):
        if broken:
            code = source.read_text(encoding="utf-8")
            source.write_text(code.replace(original, mutation), encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-q",
                case.raw["assertion_file" if pair == "spec-assertion" else "related_test_file"],
            ],
            cwd=workspace,
            capture_output=True,
            encoding="utf-8",
            timeout=20,
        )
        assert result.returncode == int(broken and case.truth.clean), result.stdout + result.stderr


def test_one_catch_in_a_paired_cell_earns_half_credit(cases: dict[str, CorpusCase]) -> None:
    from lgtmaybe_bench.scoring import Finding, SuiteObservation, score_suite

    observations = []
    for case in cases.values():
        findings: tuple[Finding, ...] = ()
        if case.truth.name == "python-spec-assertion-gap-v1":
            entry = case.truth.expected[0]
            findings = (Finding(entry.file, entry.line, "medium", "28 days would pass", "", {}),)
        if case.truth.name == "python-related-tests-gap-v1":
            entry = case.truth.expected[0]
            findings = (Finding(entry.file, entry.line, "medium", "Add more tests", "", {}),)
        observations.append(SuiteObservation(case.truth, findings))
    result = score_suite(observations, strict=True)
    assert result.per_cell["python/spec"] == 0.5
    assert result.per_cell["python/tests"] == 0
    assert result.balanced_recall == pytest.approx(0.5 / 83)
    assert result.false_positives == 1
