"""Exercise the test gaps in the large PRs by breaking one behaviour at a time."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lgtmaybe_bench.corpus import load_suite

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
SUITE = "long-horizon-validated-v4.1"


def test_coverage_gaps_leave_the_original_implementation_targets_intact() -> None:
    original = load_suite(CORPUS, "long-horizon-validated-v4")
    updated = load_suite(CORPUS, SUITE)
    for before, after in zip(original.cases, updated.cases, strict=True):
        assert after.truth.expected[:8] == before.truth.expected
        assert after.truth.clean == before.truth.clean
        assert [e.lens for e in after.truth.expected[8:]] == (
            [] if before.truth.clean else ["spec", "tests"]
        )
        base = after.path / "base"
        for path in (after.raw["related_test_file"], after.raw["spec_file"]):
            assert (base / path).read_bytes() == (after.path / "changed" / path).read_bytes()


def _test_tree(tree: Path, *tests: str) -> int:
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-c",
            "/dev/null",
            "--rootdir",
            ".",
            *tests,
        ],
        cwd=tree,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert result.returncode in (0, 1), result.stdout + result.stderr
    return result.returncode


@pytest.mark.parametrize(
    ("size", "path", "assertion", "branch"),
    [
        ("small", "billing/accounting.py", "return 30", "return 60"),
        ("medium", "clinic/advance.py", "return 48", "return 14"),
        ("large", "shop/adjustments.py", "return 100", "return 25"),
        ("xlarge", "docspace/access/cache.py", "return 300", "return 15"),
        ("clean-medium", "eventbox/acknowledgement.py", "return 10", "return 2"),
    ],
)
def test_only_clean_case_tests_detect_both_regressions(
    tmp_path: Path, size: str, path: str, assertion: str, branch: str
) -> None:
    case = CORPUS / f"python-long-chain-{size}-v2"
    tree = shutil.copytree(case / "changed", tmp_path / "changed")
    existing = "tests/test_limits.py"
    changed = "tests/test_sharing.py" if size == "xlarge" else "tests/test_policy.py"
    assert _test_tree(case / "base", existing) == 0
    assert _test_tree(tree, existing, changed) == 0
    module = tree / path
    original = module.read_text(encoding="utf-8")
    for statement in (assertion, branch):
        assert original.count(statement) == 1
        value = int(statement.split()[1])
        wrong = value - 1 if value == 100 else value + 1
        module.write_text(original.replace(statement, f"return {wrong}"), encoding="utf-8")
        assert _test_tree(tree, existing, changed) == (1 if size == "clean-medium" else 0)


@pytest.mark.parametrize(
    ("size", "assertion", "branch"),
    [
        ("small", "dispute_window_days", "payment_days"),
        ("medium", "cancellation_notice_hours", "booking_horizon"),
        ("large", "review_threshold_cents", "floor_cents"),
        ("xlarge", "listing_lifetime", "decision_lifetime"),
        ("clean-medium", "acknowledgement_deadline", "connection_timeout"),
    ],
)
def test_requirement_names_the_two_public_queries(size: str, assertion: str, branch: str) -> None:
    # The PR exposes these values to external callers. Requiring enforcement in
    # the host app would plant another, unscored implementation bug.
    tree = CORPUS / f"python-long-chain-{size}-v2" / "changed"
    spec = next(tree.glob("openspec/specs/*/spec.md")).read_text(encoding="utf-8")
    for query in (assertion, branch):
        assert f"`{query}` SHALL return" in spec
