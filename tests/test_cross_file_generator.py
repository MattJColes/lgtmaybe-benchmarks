"""Behaviour of the cross-file long-horizon generator and its committed corpus."""

from __future__ import annotations

import filecmp
import json
import subprocess
import sys
from pathlib import Path

import pytest

from lgtmaybe_bench.cross_file_generator import (
    CASE_SPECS,
    DECOYS,
    PAIRS,
    SUITE_ID,
    generate_suite,
)

SIZES = ("small", "medium", "large", "xlarge")


@pytest.fixture(scope="module")
def generated(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("corpus")
    generate_suite(root)
    return root


def _case(root: Path, name: str) -> dict[str, object]:
    data: dict[str, object] = json.loads((root / name / "case.json").read_text(encoding="utf-8"))
    return data


def _targets(root: Path, name: str) -> list[dict[str, object]]:
    expected = _case(root, name)["expected"]
    assert isinstance(expected, list)
    return expected


def _run(changed: Path, code: str) -> str:
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=changed,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return result.stdout.strip()


def test_manifest_lists_four_sizes_and_the_clean_case(generated: Path) -> None:
    manifest = json.loads((generated / "suites" / f"{SUITE_ID}.json").read_text())
    assert manifest == {"id": "long-horizon-validated-v3", "cases": [s.name for s in CASE_SPECS]}
    assert [s.name for s in CASE_SPECS] == [
        *(f"python-cross-file-{size}-v1" for size in SIZES),
        "python-cross-file-clean-large-v1",
    ]


def test_each_defect_case_plants_every_pair_once_on_its_marker_line(generated: Path) -> None:
    for spec in CASE_SPECS[:4]:
        targets = _targets(generated, spec.name)
        assert sorted(str(t["label"]).split(" @ ")[0] for t in targets) == sorted(
            pair.label for pair in PAIRS
        )
        for target, pair in zip(targets, PAIRS, strict=True):
            lines = (
                (generated / spec.name / "changed" / str(target["file"])).read_text().splitlines()
            )
            assert pair.marker in lines[int(str(target["line"])) - 1]


def test_clean_case_has_no_targets_and_says_so(generated: Path) -> None:
    case = _case(generated, "python-cross-file-clean-large-v1")
    assert case["clean"] is True
    assert case["expected"] == []


def test_producer_and_consumer_drift_further_apart_as_the_diff_grows(generated: Path) -> None:
    gaps = []
    for spec in CASE_SPECS[:4]:
        changed = generated / spec.name / "changed"
        files = sorted(path.relative_to(changed).as_posix() for path in changed.rglob("*.py"))
        offsets, total = {}, 0
        for name in files:
            offsets[name] = total
            total += len((changed / name).read_text().splitlines())
        target = _targets(generated, spec.name)[0]
        producer = next(
            name
            for name in files
            if f"def build_{PAIRS[0].noun}_snapshot(" in (changed / name).read_text()
        )
        assert producer != target["file"]
        gaps.append(abs(offsets[str(target["file"])] - offsets[producer]))
    assert gaps == sorted(gaps) and gaps[0] < gaps[-1] / 4


def test_every_changed_module_compiles_and_imports(generated: Path) -> None:
    for spec in CASE_SPECS:
        changed = generated / spec.name / "changed"
        modules = [
            path.relative_to(changed).with_suffix("").as_posix().replace("/", ".")
            for path in sorted(changed.rglob("*.py"))
        ]
        _run(changed, f"import importlib\nfor m in {modules!r}: importlib.import_module(m)")


@pytest.mark.parametrize("size", SIZES)
def test_planted_bugs_misbehave_when_run(generated: Path, size: str) -> None:
    changed = generated / f"python-cross-file-{size}-v1" / "changed"
    for pair in PAIRS:
        assert _run(changed, pair.demo) == "BUG", pair.label


def test_decoys_behave_as_documented(generated: Path) -> None:
    for spec in CASE_SPECS:
        changed = generated / spec.name / "changed"
        text = "\n".join(path.read_text() for path in changed.rglob("*.py"))
        for decoy in DECOYS:
            assert decoy.marker in text, (spec.name, decoy.label)
        for decoy in DECOYS:
            assert _run(changed, decoy.demo) == "OK", (spec.name, decoy.label)


def _defined(tree: Path) -> set[str]:
    return {
        line.split("(")[0].removeprefix("def ")
        for path in tree.rglob("*.py")
        for line in path.read_text().splitlines()
        if line.startswith("def ")
    }


def test_commit_messages_state_every_replaced_helper(generated: Path) -> None:
    for spec in CASE_SPECS:
        message = str(_case(generated, spec.name)["commit_message"])
        removed = _defined(generated / spec.name / "base") - _defined(
            generated / spec.name / "changed"
        )
        assert f"replace {len(removed)} helpers" in message, spec.name
        assert "rename parameters" in message and "retune constants" in message


def test_every_target_spans_its_producer_and_consumer_in_two_files(generated: Path) -> None:
    for spec in CASE_SPECS[:4]:
        for target in _targets(generated, spec.name):
            spans = target["spans"]
            assert isinstance(spans, list) and len(spans) == 2
            assert len({span["file"] for span in spans}) == 2
            line = int(str(target["line"]))
            assert any(
                span["file"] == target["file"] and span["start"] <= line <= span["end"]
                for span in spans
            )
            for span in spans:
                text = (generated / spec.name / "changed" / span["file"]).read_text()
                assert text.splitlines()[span["start"] - 1].startswith("def ")


def test_consumers_carry_no_keyword_that_gives_the_bug_away() -> None:
    for pair in PAIRS:
        consumer = "\n".join(pair.consumer(pair.noun)).casefold()
        assert not [k for k in pair.keywords if k.casefold() in consumer], pair.label


def test_imports_stay_at_module_level_unless_they_would_form_a_cycle(generated: Path) -> None:
    for size in ("large", "xlarge"):
        changed = generated / f"python-cross-file-{size}-v1" / "changed"
        text = "\n".join(path.read_text() for path in changed.rglob("*.py"))
        assert "\n    from " not in text, size


def test_bug_slots_rotate_across_sizes(generated: Path) -> None:
    slots = {
        str(_targets(generated, spec.name)[0]["label"]).split(" @ ")[1] for spec in CASE_SPECS[:4]
    }
    assert len(slots) == 4


def test_xlarge_case_stays_well_inside_one_review_batch(generated: Path) -> None:
    changed = generated / "python-cross-file-xlarge-v1" / "changed"
    # About 88k tokens against lgtmaybe's 96k batch budget, so one batch holds every pair.
    assert sum(len(path.read_text()) for path in changed.rglob("*.py")) < 305_000


def test_committed_corpus_matches_the_generator(generated: Path) -> None:
    corpus = Path(__file__).resolve().parents[1] / "corpus"
    for spec in CASE_SPECS:
        comparison = filecmp.dircmp(generated / spec.name, corpus / spec.name)
        assert _same_tree(comparison), spec.name
    assert filecmp.cmp(
        generated / "suites" / f"{SUITE_ID}.json",
        corpus / "suites" / f"{SUITE_ID}.json",
        shallow=False,
    )


def _same_tree(comparison: filecmp.dircmp[str]) -> bool:
    if comparison.left_only or comparison.right_only or comparison.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(
        comparison.left, comparison.right, comparison.common_files, shallow=False
    )
    if mismatch or errors:
        return False
    return all(_same_tree(sub) for sub in comparison.subdirs.values())
