from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from lgtmaybe_bench.cli import main
from lgtmaybe_bench.replay import filter_reason, replay_filters


def _finding(
    line: int,
    title: str,
    category: str,
    *,
    confidence: int | None,
    broad: bool = False,
    finding_id: str | None = None,
) -> dict[str, Any]:
    finding: dict[str, Any] = {
        "path": "app.py",
        "line": line,
        "severity": "high",
        "title": title,
        "body": "",
        "category": category,
        "confidence": confidence,
        "broad": broad,
    }
    if finding_id is not None:
        finding["finding_id"] = finding_id
    return finding


def _observation(case: dict[str, Any], findings: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "repeat": 1,
        "case": case["name"],
        "observation_id": f"obs-{case['name']}",
        "ground_truth": case,
        "findings": findings,
        "calls": [],
        "wall_seconds": 1.0,
        "wall_excluding_truncation_seconds": 1.0,
        "truncation_lenses": [],
        "input_tokens": 10,
        "output_tokens": 2,
        "reasoning_tokens": 0,
        "failures": 0,
    }


def _run(suite: str, observations: list[dict[str, Any]], **config: Any) -> dict[str, Any]:
    return {
        "schema_version": 2,
        "run_id": "run-replay",
        "status": "complete",
        "timestamp": "2026-12-15T00:00:00Z",
        "lgtmaybe_version": "lgtmaybe 4.1.0",
        "configuration": {
            "suite": suite,
            "profile": "canonical-breadth",
            "provider": "ollama",
            "model": "fake",
            "repeats": 1,
            "cases": [observation["case"] for observation in observations],
            "max_tokens": None,
            **config,
        },
        "observations": observations,
    }


BUGGY = {
    "name": "python-runtime-safety-v3",
    "changed_file": "app.py",
    "language": "python",
    "clean": False,
    "expected": [
        {"label": "injection", "lens": "security", "line": 1, "keywords": ["inject"]},
        {"label": "bounds", "lens": "correctness", "line": 10, "keywords": ["off-by-one"]},
    ],
    "forbidden": [],
}
CLEAN = {
    "name": "python-clean-v1",
    "changed_file": "app.py",
    "language": "python",
    "clean": True,
    "clean_trap": "a loop that looks wrong but is right",
    "expected": [],
    "forbidden": [],
}


def _breadth_run(**config: Any) -> dict[str, Any]:
    return _run(
        "breadth-validated-v2",
        [
            _observation(
                BUGGY,
                [
                    _finding(1, "SQL injection", "security", confidence=9),
                    _finding(10, "off-by-one in the loop", "correctness", confidence=4),
                    _finding(12, "Consider a helper", "complexity", confidence=8, broad=True),
                    _finding(
                        40,
                        "Service reaches into the store",
                        "architecture",
                        confidence=None,
                        broad=True,
                        finding_id="architecture-finding",
                    ),
                    _finding(
                        50, "Change misses the stated goal", "intent", confidence=6, broad=True
                    ),
                ],
            ),
            _observation(CLEAN, [_finding(3, "Delete this branch", "ponytail", confidence=3)]),
        ],
        **config,
    )


@pytest.mark.parametrize(
    ("finding", "min_confidence", "drop_broad", "reason"),
    [
        (_finding(1, "t", "security", confidence=4), 5, True, "confidence"),
        (_finding(1, "t", "security", confidence=5), 5, True, None),
        (_finding(1, "t", "security", confidence=None), 5, True, None),
        (_finding(1, "t", "security", confidence=1), 0, True, None),
        (_finding(1, "t", "feature-completeness", confidence=6), 5, True, "confidence"),
        (_finding(1, "t", "feature-completeness", confidence=6), 0, False, "confidence"),
        (_finding(1, "t", "correctness", confidence=9, broad=True), 5, True, "broad"),
        (_finding(1, "t", "correctness", confidence=9, broad=True), 5, False, None),
        (_finding(1, "t", "correctness", confidence=2, broad=True), 5, True, "confidence"),
        (_finding(1, "t", "intent", confidence=9, broad=True), 5, True, None),
        (_finding(1, "t", "spec", confidence=9, broad=True), 5, True, None),
        (_finding(1, "t", "feature-completeness", confidence=9, broad=True), 5, True, None),
    ],
)
def test_filter_reason_mirrors_lgtmaybe(
    finding: dict[str, Any], min_confidence: int, drop_broad: bool, reason: str | None
) -> None:
    assert (
        filter_reason(finding, min_confidence=min_confidence, drop_broad_findings=drop_broad)
        == reason
    )


def test_replay_scores_a_breadth_run_both_ways_and_names_each_drop() -> None:
    report = replay_filters(_breadth_run())

    assert report["filters"] == {"min_confidence": 5, "drop_broad_findings": True}
    assert report["unfiltered"]["recall"] == 1.0
    assert report["filtered"]["recall"] == 0.5
    assert report["unfiltered"]["per_lens"] == {"correctness": 1.0, "security": 1.0}
    assert report["filtered"]["per_lens"] == {"correctness": 0.0, "security": 1.0}
    assert report["unfiltered"]["clean_pass_rate"] == 0.0
    assert report["filtered"]["clean_pass_rate"] == 1.0
    assert report["unfiltered"]["false_positives"] == 2
    assert report["filtered"]["false_positives"] == 0
    assert report["dropped"] == {
        "confidence": {
            "correctness": {"true_positive": 1},
            "ponytail": {"false_positive": 1},
        },
        "broad": {
            "architecture": {"unadjudicated": 1},
            "complexity": {"false_positive": 1},
        },
    }


def test_replay_applies_stored_adjudications() -> None:
    report = replay_filters(_breadth_run(), adjudications={"architecture-finding": "true_positive"})

    assert report["dropped"]["broad"]["architecture"] == {"true_positive": 1}


def test_replay_with_both_filters_off_changes_nothing() -> None:
    report = replay_filters(_breadth_run(), min_confidence=0, drop_broad_findings=False)

    assert report["dropped"] == {"confidence": {}, "broad": {}}
    assert report["filtered"] == report["unfiltered"]


def test_replay_scores_a_long_horizon_run_with_its_scorer() -> None:
    case = {
        "name": "python-context-small-v3",
        "changed_file": "app.py",
        "expected": [{"label": "bug", "lens": "correctness", "line": 1, "keywords": ["bug"]}],
        "forbidden": [],
    }
    run = _run(
        "long-horizon-validated-v2",
        [
            _observation(case, [_finding(1, "Off by one bug", "correctness", confidence=3)]),
            _observation(CLEAN, [_finding(2, "Tidy this up", "complexity", confidence=9)]),
        ],
    )

    report = replay_filters(run)

    assert report["unfiltered"]["recall"] == 1.0
    assert report["filtered"]["recall"] == 0.0
    assert report["unfiltered"]["clean_pass_rate"] == 0.0
    assert report["filtered"]["clean_pass_rate"] == 0.0
    assert report["dropped"] == {
        "confidence": {"correctness": {"true_positive": 1}},
        "broad": {},
    }


@pytest.mark.parametrize(
    ("config", "status", "reason"),
    [
        ({"min_confidence": 5}, "complete", "already filtered"),
        ({"drop_broad_findings": True}, "complete", "already filtered"),
        ({}, "partial", "did not complete"),
    ],
)
def test_replay_refuses_filtered_or_incomplete_runs(
    config: dict[str, Any], status: str, reason: str
) -> None:
    run = _breadth_run(**config)
    run["status"] = status

    with pytest.raises(ValueError, match=reason):
        replay_filters(run)


@pytest.mark.parametrize("value", [0, "unsupported"])
def test_replay_accepts_runs_recorded_unfiltered(value: object) -> None:
    run = _breadth_run(min_confidence=value, drop_broad_findings=value and "unsupported")

    assert replay_filters(run)["filtered"]["recall"] == 0.5


def test_cli_prints_the_replay_as_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    raw_path = tmp_path / "results" / "raw" / "run.json"
    raw_path.parent.mkdir(parents=True)
    raw_path.write_text(json.dumps(_breadth_run()), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    main(["replay-filters", "--run", str(raw_path), "--keep-broad-findings"])

    report = json.loads(capsys.readouterr().out)
    assert report["filters"] == {"min_confidence": 5, "drop_broad_findings": False}
    assert report["dropped"]["broad"] == {}
    assert report["run_id"] == "run-replay"


def test_replay_labels_distant_findings_as_false_positives_in_strict_suites() -> None:
    run = _breadth_run()
    run["configuration"]["suite"] = "breadth-validated-v3"

    report = replay_filters(run)

    assert report["dropped"]["broad"]["architecture"] == {"false_positive": 1}
