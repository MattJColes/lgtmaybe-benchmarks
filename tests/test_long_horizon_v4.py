"""Behaviour of the authored long-horizon v4 corpus."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from collections import Counter
from graphlib import TopologicalSorter
from pathlib import Path

import pytest

from lgtmaybe_bench.corpus import load_suite
from lgtmaybe_bench.long_horizon_v4.authoring import SUITE_ID, AuthoredCase, render_case
from lgtmaybe_bench.long_horizon_v4.suite import CASES

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
LGTMAYBE_MAX_FILES = 50
CHANGED_LINES = {
    "python-long-chain-small-v1": 750,
    "python-long-chain-medium-v1": 1_500,
    "python-long-chain-large-v1": 2_300,
    "python-long-chain-xlarge-v1": 5_000,
    "python-long-chain-clean-medium-v1": 1_500,
}
DEFECT_CASES = [case for case in CASES if case.bugs]
every_case = pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
defect_case = pytest.mark.parametrize("case", DEFECT_CASES, ids=lambda case: case.name)


def _changed(case: AuthoredCase) -> Path:
    return CORPUS / case.name / "changed"


def _run(changed: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", *arguments],
        cwd=changed,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _failures(case: AuthoredCase, demos: dict[str, str], wanted: str) -> dict[str, str]:
    results = {label: _run(_changed(case), "-c", demo) for label, demo in demos.items()}
    return {
        label: result.stdout + result.stderr
        for label, result in results.items()
        if result.stdout.strip() != wanted
    }


def test_suite_has_four_sizes_and_one_clean_case() -> None:
    suite = load_suite(CORPUS, SUITE_ID)
    assert list(suite.case_ids) == list(CHANGED_LINES)
    assert [case.truth.clean for case in suite.cases] == [False, False, False, False, True]


@every_case
def test_case_metadata_matches_the_authored_places(case: AuthoredCase) -> None:
    committed = json.loads((CORPUS / case.name / "case.json").read_text(encoding="utf-8"))
    assert committed == render_case(case, _changed(case)), "run scripts/write_long_horizon_v4.py"


@every_case
def test_diff_is_about_the_documented_size_and_fits_the_file_limit(case: AuthoredCase) -> None:
    diff = subprocess.run(
        ["git", "diff", "--no-index", "--numstat", "base", "changed"],
        cwd=CORPUS / case.name,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    ).stdout.splitlines()
    changed_lines = sum(int(count) for row in diff for count in row.split("\t")[:2])
    assert changed_lines == pytest.approx(CHANGED_LINES[case.name], rel=0.08)
    assert len(diff) <= LGTMAYBE_MAX_FILES


@defect_case
def test_each_case_plants_eight_bugs_of_the_same_kinds_and_chain_lengths(
    case: AuthoredCase,
) -> None:
    assert Counter(bug.lens for bug in case.bugs) == {
        "correctness": 6,
        "security": 1,
        "performance": 1,
    }
    assert sorted(len(set(bug.places)) for bug in case.bugs) == [3, 3, 3, 3, 3, 3, 4, 4]


def test_no_bug_appears_in_two_cases() -> None:
    labels = [bug.label for case in CASES for bug in case.bugs]
    assert len(set(labels)) == len(labels)


@defect_case
def test_every_bug_crosses_files(case: AuthoredCase) -> None:
    single = [b.label for b in case.bugs if len({p.split("::")[0] for p in b.places}) < 2]
    assert single == []


@every_case
def test_planted_bugs_misbehave_when_run(case: AuthoredCase) -> None:
    assert _failures(case, {bug.label: bug.demo for bug in case.bugs}, "BUG") == {}


@every_case
def test_decoys_behave_as_documented(case: AuthoredCase) -> None:
    assert len(case.decoys) >= 4
    assert _failures(case, {decoy.label: decoy.demo for decoy in case.decoys}, "OK") == {}


@every_case
def test_cases_pass_their_own_tests_before_and_after_the_change(case: AuthoredCase) -> None:
    for tree in ("base", "changed"):
        result = _run(
            CORPUS / case.name / tree,
            *("-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "/dev/null", "--rootdir", "."),
            "tests",
        )
        assert result.returncode == 0, result.stdout[-2000:]


@every_case
def test_modules_do_not_import_each_other_in_a_cycle(case: AuthoredCase) -> None:
    changed = _changed(case)
    modules = {
        path.relative_to(changed).with_suffix("").as_posix().replace("/", "."): path
        for path in changed.rglob("*.py")
    }
    graph: dict[str, set[str]] = {}
    for name, path in modules.items():
        nodes = list(ast.walk(ast.parse(path.read_text(encoding="utf-8"))))
        imported = {str(node.module) for node in nodes if isinstance(node, ast.ImportFrom)}
        imported |= {a.name for node in nodes if isinstance(node, ast.Import) for a in node.names}
        graph[name] = imported & modules.keys()
    TopologicalSorter(graph).prepare()
