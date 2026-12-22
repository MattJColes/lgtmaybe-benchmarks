"""Replay lgtmaybe's review filters offline on one stored, unfiltered run.

Canonical runs pin both filters off, so every lens is scored on its own output.
Both filters act after reflection and read only values each stored finding
records (``confidence``, ``broad`` and ``category``), so applying them here gives
the filtered result for the very same model output, with no model call and no
run-to-run noise. The rule mirrors lgtmaybe's reflection floor and broad drop;
the benchmark never imports lgtmaybe, so these constants follow its source.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from lgtmaybe_bench.corrections import suite_case
from lgtmaybe_bench.reporting import (
    STRICT_SCORING_SUITE_IDS,
    SUITE_SCORED_IDS,
    resolve_suite_id,
    run_quality,
)
from lgtmaybe_bench.runner import RAW_COMPLETE
from lgtmaybe_bench.scoring import (
    classify_case_findings,
    classify_suite_findings,
    parse_findings,
)

DEFAULT_MIN_CONFIDENCE = 5
#: lgtmaybe holds feature-completeness findings to this floor whatever min_confidence is.
FEATURE_COMPLETENESS_MIN_CONFIDENCE = 7
#: Categories lgtmaybe never drops as broad: their findings are broad by nature.
BROAD_KEPT_CATEGORIES = frozenset({"intent", "spec", "feature-completeness"})
CONFIDENCE = "confidence"
BROAD = "broad"
#: Scorer classes reported as false positives in a replay's drop counts.
_FALSE_POSITIVE_CLASSES = frozenset(
    {"forbidden", "clean_case", "unexpected_near", "unexpected_far", "adjudicated", "unexpected"}
)


def filter_reason(
    finding: dict[str, Any], *, min_confidence: int, drop_broad_findings: bool
) -> str | None:
    """Which filter drops ``finding``, or None when it survives both.

    lgtmaybe applies the confidence floor inside reflection, before the broad
    drop, so a finding both filters would drop counts under confidence. An
    unscored finding always survives the floor.
    """
    category = finding.get("category")
    floor = min_confidence
    if category == "feature-completeness":
        floor = max(floor, FEATURE_COMPLETENESS_MIN_CONFIDENCE)
    confidence = finding.get("confidence")
    if (
        floor > 0
        and isinstance(confidence, int)
        and not isinstance(confidence, bool)
        and confidence < floor
    ):
        return CONFIDENCE
    if (
        drop_broad_findings
        and finding.get("broad") is True
        and category not in BROAD_KEPT_CATEGORIES
    ):
        return BROAD
    return None


def _check_replayable(raw: dict[str, Any]) -> None:
    if raw.get("status", RAW_COMPLETE) != RAW_COMPLETE:
        raise ValueError(f"run {raw.get('run_id')} did not complete; replay needs a complete run")
    config = raw.get("configuration", {})
    confidence = config.get("min_confidence")
    if (isinstance(confidence, int) and confidence > 0) or config.get(
        "drop_broad_findings"
    ) is True:
        raise ValueError(
            f"run {raw.get('run_id')} was already filtered (min_confidence {confidence}, "
            f"drop_broad_findings {config.get('drop_broad_findings')}); replay needs an "
            "unfiltered run"
        )


def _bucket(classification: str) -> str:
    return "false_positive" if classification in _FALSE_POSITIVE_CLASSES else classification


def replay_filters(
    raw: dict[str, Any],
    *,
    pooled: bool = False,
    min_confidence: int = DEFAULT_MIN_CONFIDENCE,
    drop_broad_findings: bool = True,
    adjudications: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Score ``raw`` unfiltered and filtered, and count what each filter dropped.

    Dropped findings are counted by filter, then by their lgtmaybe category, then
    by the class the leaderboard scorer gave them in the unfiltered run, summed
    over repeats. A dropped catch only costs recall when no surviving duplicate
    catches the same bug; the filtered metrics show that net effect.
    """
    _check_replayable(raw)
    suite = resolve_suite_id(str(raw["configuration"].get("suite", "legacy-v1")))
    if pooled:
        if suite not in STRICT_SCORING_SUITE_IDS:
            raise ValueError("pooled replay requires a strict scoring suite")
        config = raw["configuration"]
        expected = {
            (case, repeat) for case in config["cases"] for repeat in range(1, config["repeats"] + 1)
        }
        observations = raw["observations"]
        observed = {(obs["case"], obs["repeat"]) for obs in observations}
        if len(observations) != len(expected) or observed != expected:
            raise ValueError("pooled replay requires one observation per case and repeat")
        truth = {obs["case"]: obs["ground_truth"] for obs in observations}
        if any(obs["ground_truth"] != truth[obs["case"]] for obs in observations):
            raise ValueError("pooled replay requires the same ground truth across repeats")
        if not any(case["expected"] for case in truth.values()):
            raise ValueError("pooled replay requires at least one planted issue")
    suite_scored = suite in SUITE_SCORED_IDS
    filtered = deepcopy(raw)
    dropped: dict[str, dict[str, dict[str, int]]] = {CONFIDENCE: {}, BROAD: {}}
    for observation in filtered["observations"]:
        case = suite_case(suite, observation["ground_truth"])
        findings = parse_findings(observation["findings"])
        classes = (
            classify_suite_findings(
                case, findings, adjudications, closed_world=suite in STRICT_SCORING_SUITE_IDS
            )
            if suite_scored
            else classify_case_findings(case, findings)
        )
        kept: list[dict[str, Any]] = []
        for stored, (classification, _) in zip(observation["findings"], classes, strict=True):
            reason = filter_reason(
                stored, min_confidence=min_confidence, drop_broad_findings=drop_broad_findings
            )
            if reason is None:
                kept.append(stored)
                continue
            category = str(stored.get("category") or "uncategorised")
            counts = dropped[reason].setdefault(category, {})
            bucket = _bucket(classification)
            counts[bucket] = counts.get(bucket, 0) + 1
        observation["findings"] = kept
    config = raw["configuration"]
    return {
        "run_id": raw.get("run_id"),
        "suite": config.get("suite"),
        "model": config.get("model"),
        "lgtmaybe_version": raw.get("lgtmaybe_version"),
        "filters": {"min_confidence": min_confidence, "drop_broad_findings": drop_broad_findings},
        "unfiltered": run_quality(raw, adjudications, pooled=pooled),
        "filtered": run_quality(filtered, adjudications, pooled=pooled),
        "dropped": {
            reason: {
                category: dict(sorted(counts.items())) for category, counts in sorted(by.items())
            }
            for reason, by in dropped.items()
        },
    }
