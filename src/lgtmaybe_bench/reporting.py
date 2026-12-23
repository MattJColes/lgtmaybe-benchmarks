"""Rescore raw runs and generate deterministic Markdown reports."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from statistics import median
from typing import Any

from lgtmaybe_bench.adjudication import load_adjudications
from lgtmaybe_bench.cli import resolved_concurrency
from lgtmaybe_bench.corrections import suite_case
from lgtmaybe_bench.costs import (
    best_value,
    changed_lines,
    estimate_cost,
    load_prices,
    usd_label,
)
from lgtmaybe_bench.profiles import get_profile
from lgtmaybe_bench.report_versions import reported_version
from lgtmaybe_bench.runner import RAW_COMPLETE as COMPLETE
from lgtmaybe_bench.scoring import (
    AggregateMetrics,
    CaseScore,
    Range,
    RepeatMetrics,
    SuiteAggregateMetrics,
    SuiteObservation,
    SuiteRepeatMetrics,
    SuiteScore,
    aggregate_repeats,
    aggregate_suite_repeats,
    call_completeness,
    effort_label,
    lens_completeness,
    overall_score,
    parse_case,
    parse_findings,
    score_case,
    score_suite,
    stage_failures,
)

START = "<!-- BENCH_RESULTS_START -->"
END = "<!-- BENCH_RESULTS_END -->"
README_RESULT_LIMIT = 10
LENSES = (
    "security",
    "correctness",
    "performance",
    "complexity",
    "tests",
    "documentation",
    "deprecation",
    "intent",
    "ponytail",
    "spec",
)


@dataclass(frozen=True, slots=True)
class ScoredRun:
    raw: dict[str, Any]
    repeats: list[RepeatMetrics]
    per_lens: dict[str, Range]
    clean: bool
    coverage: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ScoredSuiteRun:
    raw: dict[str, Any]
    repeats: list[SuiteRepeatMetrics]
    aggregate: SuiteAggregateMetrics


def _combine(scores: list[CaseScore], completeness: float | None = None) -> CaseScore:
    caught = sum(score.caught for score in scores)
    planted = sum(score.planted for score in scores)
    forbidden = sum(score.forbidden_hits for score in scores)
    unexpected = sum(score.unexpected for score in scores)
    adjudicable = sum(score.adjudicable for score in scores)
    recall = caught / planted
    precision = 1.0 if adjudicable == 0 else caught / adjudicable
    combined = overall_score(recall, precision)
    if completeness is not None:
        combined *= completeness
    lenses = {lens for score in scores for lens in score.per_lens_counts}
    per_lens_counts: dict[str, tuple[int, int]] = {}
    for lens in lenses:
        lens_caught = sum(score.per_lens_counts.get(lens, (0, 0))[0] for score in scores)
        lens_planted = sum(score.per_lens_counts.get(lens, (0, 0))[1] for score in scores)
        per_lens_counts[lens] = (lens_caught, lens_planted)
    per_lens = {
        lens: lens_caught / lens_planted
        for lens, (lens_caught, lens_planted) in per_lens_counts.items()
    }
    return CaseScore(
        caught,
        planted,
        forbidden,
        unexpected,
        adjudicable,
        recall,
        precision,
        combined,
        forbidden == 0,
        per_lens,
        per_lens_counts,
    )


def _score_observation(raw: dict[str, Any], obs: dict[str, Any]) -> CaseScore:
    suite = _stored_suite(raw)
    case, findings = suite_case(suite, obs["ground_truth"]), parse_findings(obs["findings"])
    return score_case(case, findings, count_duplicates=suite not in STRICT_SCORING_SUITE_IDS)


def _score_run(raw: dict[str, Any]) -> ScoredRun:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for observation in raw["observations"]:
        grouped.setdefault(int(observation["repeat"]), []).append(observation)
    repeats: list[RepeatMetrics] = []
    lens_values: dict[str, list[float]] = {}
    bugs_by_size: dict[str, list[int]] = {}
    gaps: list[int] = []
    clean = True
    max_tokens = raw["configuration"].get("max_tokens")
    for repeat_observations in grouped.values():
        scores = [_score_observation(raw, obs) for obs in repeat_observations]
        if _stored_suite(raw) == COVERAGE_LONG_HORIZON_SUITE_ID:
            caught = 0
            for obs, score in zip(repeat_observations, scores, strict=True):
                if score.planted:
                    gap_count = sum(
                        score.per_lens_counts.get(lens, (0, 0))[0] for lens in ("spec", "tests")
                    )
                    bugs_by_size.setdefault(obs["case"], []).append(score.caught - gap_count)
                    caught += gap_count
            gaps.append(caught)
        completeness = lens_completeness(repeat_observations)
        combined = _combine(scores, completeness)
        clean = clean and combined.clean
        for lens, value in combined.per_lens.items():
            lens_values.setdefault(lens, []).append(value)
        truncation_lenses: list[str] = []
        wall_excluding_truncation = 0.0
        for observation in repeat_observations:
            truncated_calls = [
                call
                for call in observation.get("calls", [])
                if call.get("truncated")
                or (max_tokens is not None and int(call.get("output_tokens", 0)) >= int(max_tokens))
            ]
            truncation_lenses.extend(observation["truncation_lenses"])
            truncation_lenses.extend(str(call["label"]) for call in truncated_calls)
            wall_excluding_truncation += (
                max(
                    0.0,
                    float(observation["wall_seconds"])
                    - sum(float(call["elapsed_seconds"]) for call in truncated_calls),
                )
                if truncated_calls
                else float(observation["wall_excluding_truncation_seconds"])
            )
        repeats.append(
            RepeatMetrics(
                combined,
                completeness,
                sum(float(obs["wall_seconds"]) for obs in repeat_observations),
                wall_excluding_truncation,
                tuple(truncation_lenses),
                sum(int(obs["input_tokens"]) for obs in repeat_observations),
                sum(int(obs["output_tokens"]) for obs in repeat_observations),
                sum(int(obs["reasoning_tokens"]) for obs in repeat_observations),
                sum(int(obs["failures"]) for obs in repeat_observations),
                call_completeness(repeat_observations),
            )
        )
    if not repeats:
        raise ValueError("raw run contains no observations")
    return ScoredRun(
        raw,
        repeats,
        {
            lens: Range(float(median(values)), min(values), max(values))
            for lens, values in lens_values.items()
        },
        clean,
        {
            "handles_large_prs": len(bugs_by_size) == 4
            and all(median(counts) >= 6 for counts in bugs_by_size.values()),
            "test_gaps": median(gaps),
        }
        if gaps and _is_long_horizon_canonical(raw, COVERAGE_LONG_HORIZON_SUITE_ID)
        else {},
    )


def _score_suite_run(
    raw: dict[str, Any], adjudications: dict[str, str] | None = None
) -> ScoredSuiteRun:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for observation in raw["observations"]:
        grouped.setdefault(int(observation["repeat"]), []).append(observation)
    repeats: list[SuiteRepeatMetrics] = []
    max_tokens = raw["configuration"].get("max_tokens")
    for repeat_observations in grouped.values():
        score = score_suite(
            [
                SuiteObservation(
                    suite_case(_stored_suite(raw), obs["ground_truth"]),
                    parse_findings(obs["findings"]),
                )
                for obs in repeat_observations
            ],
            adjudications,
            lens_completeness(repeat_observations),
            strict=_stored_suite(raw) in STRICT_SCORING_SUITE_IDS,
        )
        truncation_lenses: list[str] = []
        wall_excluding_truncation = 0.0
        for observation in repeat_observations:
            truncated_calls = [
                call
                for call in observation.get("calls", [])
                if call.get("truncated")
                or (max_tokens is not None and int(call.get("output_tokens", 0)) >= int(max_tokens))
            ]
            truncation_lenses.extend(observation.get("truncation_lenses", []))
            truncation_lenses.extend(str(call["label"]) for call in truncated_calls)
            wall_excluding_truncation += (
                max(
                    0.0,
                    float(observation["wall_seconds"])
                    - sum(float(call["elapsed_seconds"]) for call in truncated_calls),
                )
                if truncated_calls
                else float(observation["wall_excluding_truncation_seconds"])
            )
        repeats.append(
            SuiteRepeatMetrics(
                score,
                sum(float(observation["wall_seconds"]) for observation in repeat_observations),
                wall_excluding_truncation,
                tuple(truncation_lenses),
                sum(int(observation["input_tokens"]) for observation in repeat_observations),
                sum(int(observation["output_tokens"]) for observation in repeat_observations),
                sum(int(observation["reasoning_tokens"]) for observation in repeat_observations),
                sum(int(observation["failures"]) for observation in repeat_observations),
                call_completeness(repeat_observations),
            )
        )
    if not repeats:
        raise ValueError("raw run contains no observations")
    return ScoredSuiteRun(raw, repeats, aggregate_suite_repeats(repeats))


def _median(value: Any, *, percent: bool = False) -> str:
    scale = 100 if percent else 1
    suffix = "%" if percent else ""
    digits = 1 if percent else 2
    return f"{value.median * scale:.{digits}f}{suffix}"


def _score_label(value: Range, repeats: int) -> str:
    """Median score, flagging a single repeat as the noisier measurement."""
    return _median(value, percent=True) + (" (1 run)" if repeats == 1 else "")


def _iso_date(timestamp: str) -> str:
    return timestamp.partition("T")[0]


def _count_median(value: Range) -> str:
    return f"{value.median:g}"


def _settings(config: dict[str, Any]) -> str:
    provider = str(config["provider"])
    profile_values: dict[str, Any] | None = None
    resolved = config.get("resolved_profile")
    base_profile = config.get("base_profile")
    overrides = config.get("diagnostic_overrides")
    if (
        config.get("profile") == "diagnostic-custom-v1"
        and isinstance(resolved, dict)
        and isinstance(overrides, list)
    ):
        # Compare against the run's own resolved profile minus what it actually overrode, so a
        # later edit to the base profile cannot rewrite a published run's settings summary.
        overridden = set(overrides)
        profile_values = {key: value for key, value in resolved.items() if key not in overridden}
    elif config.get("profile") == "diagnostic-custom-v1" and isinstance(base_profile, str):
        try:
            profile_values = asdict(get_profile(base_profile))
        except ValueError:
            profile_values = None
    elif isinstance(resolved, dict):
        profile_values = resolved
    elif isinstance(config.get("profile"), str):
        try:
            profile = get_profile(config["profile"])
        except ValueError:
            pass
        else:
            profile_values = {
                "reasoning_effort": profile.reasoning_effort,
                "preset": profile.preset,
                "max_tokens": profile.max_tokens,
                "max_input_tokens": profile.max_input_tokens,
                "repeats": profile.repeats,
            }
    values: list[str] = []
    if (effort := config.get("reasoning_effort")) and (
        profile_values is None or effort != profile_values.get("reasoning_effort")
    ):
        values.append(f"effort {effort_label(provider, effort)}")
    default_preset = profile_values.get("preset") if profile_values is not None else "full"
    if config.get("preset", "full") != default_preset:
        values.append(f"preset {config['preset']}")
    if config.get("max_tokens") is not None and (
        profile_values is None or config.get("max_tokens") != profile_values.get("max_tokens")
    ):
        values.append(f"max tokens {config['max_tokens']}")
    if config.get("max_input_tokens") is not None and (
        profile_values is None
        or config.get("max_input_tokens") != profile_values.get("max_input_tokens")
    ):
        values.append(f"max input tokens {config['max_input_tokens']}")
    for key, label in (
        ("reflect", "reflection"),
        ("recursive", "recursive review"),
        ("spec_review", "spec review"),
        ("static_analysis", "static analysis"),
        ("mid_review_retrieval", "mid-review retrieval"),
    ):
        if key in config and (profile_values is None or config[key] != profile_values.get(key)):
            values.append(f"{label} {'on' if config[key] else 'off'}")
    # A release without the lens records "unsupported": that is not a setting the run chose.
    lens = config.get("feature_completeness")
    if isinstance(lens, bool) and (
        profile_values is None or lens != profile_values.get("feature_completeness", True)
    ):
        values.append(f"feature-completeness {'on' if lens else 'off'}")
    # Same for the review filters; runs before the filters existed record neither.
    confidence = config.get("min_confidence")
    if isinstance(confidence, int) and not isinstance(confidence, bool):
        expected = profile_values.get("min_confidence", 0) if profile_values else 0
        if confidence != expected:
            values.append(f"min confidence {confidence}")
    broad = config.get("drop_broad_findings")
    if isinstance(broad, bool):
        expected = profile_values.get("drop_broad_findings", False) if profile_values else False
        if broad != expected:
            values.append("broad findings dropped" if broad else "broad findings kept")
    if config.get("triage_model"):
        values.append(f"triage {config['triage_model']}")
    if config.get("api_base"):
        values.append(f"api base {config['api_base']}")
    concurrency = int(config.get("concurrency", resolved_concurrency(provider, None)))
    if concurrency != resolved_concurrency(provider, None):
        values.append(f"concurrency {concurrency}")
    repeats = int(config.get("repeats", 3))
    profile_repeats = int(profile_values.get("repeats", 3)) if profile_values else 3
    if repeats != profile_repeats:
        values.append(f"repeats {repeats}")
    timeout = int(config.get("timeout", 7200))
    if timeout != 7200:
        values.append(f"timeout {timeout}s")
    return "; ".join(values) or "—"


LONG_HORIZON_SUITE_ID = "long-horizon"
VALIDATED_LONG_HORIZON_SUITE_ID = "long-horizon-validated"
BROADENED_LONG_HORIZON_SUITE_ID = "long-horizon-validated-v2"
CROSS_FILE_LONG_HORIZON_SUITE_ID = "long-horizon-validated-v3"
LONG_CHAIN_LONG_HORIZON_SUITE_ID = "long-horizon-validated-v4"
COVERAGE_LONG_HORIZON_SUITE_ID = "long-horizon-validated-v4.1"
CURRENT_LONG_HORIZON_SUITE_IDS = frozenset(
    {
        VALIDATED_LONG_HORIZON_SUITE_ID,
        BROADENED_LONG_HORIZON_SUITE_ID,
        CROSS_FILE_LONG_HORIZON_SUITE_ID,
        LONG_CHAIN_LONG_HORIZON_SUITE_ID,
        COVERAGE_LONG_HORIZON_SUITE_ID,
    }
)
#: The share of a case's planted bugs a model must find, at every size, to pass v4.
LARGE_PR_PASS_RECALL = 0.75
NO_VALIDATED_LONG_HORIZON = (
    "## Validated long horizon\n\nNo complete `long-horizon-validated` runs yet.\n"
)
LONG_HORIZON_PROFILE_ID = "canonical-long-horizon"
BREADTH_SUITE_ID = "breadth-validated"
HISTORICAL_BREADTH_SUITE_ID = "breadth"
ARCHITECTURE_BREADTH_SUITE_ID = "breadth-validated-v2"
HARDER_BREADTH_SUITE_ID = "breadth-validated-v3"
COVERAGE_BREADTH_SUITE_ID = "breadth-validated-v3.1"
WEAKENED_TESTS_BREADTH_SUITE_ID = "breadth-validated-v3.2"
ISSUE_BREADTH_SUITE_ID = "breadth-validated-v3.3"
CURRENT_BREADTH_SUITE_IDS = frozenset(
    {
        BREADTH_SUITE_ID,
        ARCHITECTURE_BREADTH_SUITE_ID,
        HARDER_BREADTH_SUITE_ID,
        COVERAGE_BREADTH_SUITE_ID,
        WEAKENED_TESTS_BREADTH_SUITE_ID,
        ISSUE_BREADTH_SUITE_ID,
    }
)
SUITE_SCORED_IDS = CURRENT_BREADTH_SUITE_IDS | {HISTORICAL_BREADTH_SUITE_ID, "review-options"}
CANONICAL_PROFILE_IDS = frozenset({"canonical-breadth"})
STRICT_SCORING_SUITE_IDS = frozenset(
    {
        CROSS_FILE_LONG_HORIZON_SUITE_ID,
        LONG_CHAIN_LONG_HORIZON_SUITE_ID,
        HARDER_BREADTH_SUITE_ID,
        COVERAGE_LONG_HORIZON_SUITE_ID,
        COVERAGE_BREADTH_SUITE_ID,
        WEAKENED_TESTS_BREADTH_SUITE_ID,
        ISSUE_BREADTH_SUITE_ID,
    }
)

#: Suite and profile IDs recorded by runs stored before a rename. Published raw results are
#: immutable, so reporting resolves the stored value instead of rewriting it.
SUITE_ALIASES = {"context-v1": LONG_HORIZON_SUITE_ID, "v2": HISTORICAL_BREADTH_SUITE_ID}
PROFILE_ALIASES = {
    "context-canonical-v1": LONG_HORIZON_PROFILE_ID,
    "canonical-v2": "canonical-breadth",
}


def resolve_suite_id(suite_id: str) -> str:
    """Resolve a stored suite ID to its current name, leaving unknown IDs untouched."""
    return SUITE_ALIASES.get(suite_id, suite_id)


def resolve_profile_id(profile_id: str) -> str:
    """Resolve a stored profile ID to its current name, leaving unknown IDs untouched."""
    return PROFILE_ALIASES.get(profile_id, profile_id)


def _stored_suite(raw: dict[str, Any]) -> str:
    return resolve_suite_id(str(raw.get("configuration", {}).get("suite", "")))


def _stored_profile(raw: dict[str, Any]) -> str:
    return resolve_profile_id(str(raw.get("configuration", {}).get("profile", "")))


def _attach_costs(root: Path, raw_runs: list[dict[str, Any]]) -> None:
    """Give each full-corpus run of a ranked suite its estimated cost, where one is known."""
    book = load_prices(root)

    @cache
    def lines_in(case: str) -> int | None:
        return changed_lines(root, case)

    for raw in raw_runs:
        suite = _stored_suite(raw)
        per_lines = suite in CURRENT_LONG_HORIZON_SUITE_IDS
        if (
            (per_lines or suite in CURRENT_BREADTH_SUITE_IDS)
            and raw.get("status", COMPLETE) == COMPLETE
            and raw["configuration"].get("full_corpus", False)
        ):
            raw["_cost"] = estimate_cost(raw, book, per_lines=per_lines, lines_in=lines_in)


def _cost_labels(ranked: list[tuple[dict[str, Any], float]]) -> list[str]:
    """Each ranked run's estimated cost, marking those no other run beats on score and cost."""
    costs = [raw.get("_cost") for raw, _ in ranked]
    marks = best_value(
        [
            (score, cost["usd"] if cost else None)
            for (_, score), cost in zip(ranked, costs, strict=True)
        ]
    )
    return [
        "—" if not cost else usd_label(cost["usd"]) + (" (best value)" if mark else "")
        for cost, mark in zip(costs, marks, strict=True)
    ]


def _cost_note(raw_runs: list[dict[str, Any]]) -> str:
    """Where the table's costs come from, naming every borrowed OpenRouter listing."""
    priced = [(raw, raw["_cost"]) for raw in raw_runs if raw.get("_cost")]
    if not priced:
        return ""
    days = sorted({cost["price_date"] for _, cost in priced})
    borrowed = sorted(
        {
            (str(raw["configuration"]["model"]), cost["listing"])
            for raw, cost in priced
            if raw["configuration"]["model"] != cost["listing"]
        }
    )
    note = (
        f"\nCosts are estimates from OpenRouter list prices recorded on {', '.join(days)}. "
        "`best value` marks a run that no other run here beats on both score and cost."
    )
    for model, listing in borrowed:
        note += f" `{model}` is priced as `{listing}`."
    return note + "\n"


def _render_breadth_canonical(
    raw_runs: list[dict[str, Any]],
    adjudications: dict[str, str] | None,
    suite_id: str = BREADTH_SUITE_ID,
) -> str | None:
    eligible = [
        raw
        for raw in raw_runs
        if raw.get("status", COMPLETE) == COMPLETE
        and _stored_suite(raw) == suite_id
        and _stored_profile(raw) in CANONICAL_PROFILE_IDS
        and raw.get("configuration", {}).get("profile_canonical", True)
        and raw.get("configuration", {}).get("full_corpus", False)
        and not any(observation.get("failures", 0) for observation in raw.get("observations", []))
    ]
    if not eligible:
        return None
    runs = sorted(
        (_score_suite_run(raw, adjudications) for raw in eligible),
        key=lambda run: (
            run.aggregate.balanced_f1.median,
            str(run.raw["timestamp"]),
            str(run.raw.get("run_id", "")),
        ),
        reverse=True,
    )[:README_RESULT_LIMIT]
    cost_labels = _cost_labels([(run.raw, run.aggregate.balanced_f1.median) for run in runs])
    rows: list[str] = []
    for run, cost_label in zip(runs, cost_labels, strict=True):
        score = _median(run.aggregate.balanced_f1, percent=True)
        if any(repeat.score.provisional for repeat in run.repeats):
            score += " provisional"
        rows.append(
            "| "
            + " | ".join(
                (
                    _iso_date(run.raw["timestamp"]),
                    run.raw["configuration"]["provider"],
                    run.raw["configuration"]["model"],
                    str(run.raw["lgtmaybe_version"]),
                    score,
                    cost_label,
                    _completeness_label(run.aggregate.completeness),
                    _median(run.aggregate.balanced_recall, percent=True),
                    _median(run.aggregate.precision, percent=True),
                    _count_median(run.aggregate.false_positives),
                    _median(run.aggregate.clean_pass_rate, percent=True),
                    _median(run.aggregate.adjudication_coverage, percent=True),
                    _audit_label(run.raw),
                    _settings(run.raw["configuration"]),
                )
            )
            + " |"
        )
    heading = {
        BREADTH_SUITE_ID: "Validated breadth",
        ARCHITECTURE_BREADTH_SUITE_ID: (
            "Validated breadth with architecture and feature completeness"
        ),
        ISSUE_BREADTH_SUITE_ID: "Validated breadth with issue snapshots",
        WEAKENED_TESTS_BREADTH_SUITE_ID: "Validated breadth with weakened tests",
        COVERAGE_BREADTH_SUITE_ID: "Validated breadth with test coverage",
        HARDER_BREADTH_SUITE_ID: "Validated breadth with harder targets and decoys",
    }.get(suite_id, "Historical breadth")
    caveat = (
        "The first row is the leader."
        if suite_id in CURRENT_BREADTH_SUITE_IDS
        else "Historical breadth cases contain unvalidated targets; their ranking is archival."
    )
    correction = (
        "Historical scores were recalculated from unchanged raw evidence. "
        if suite_id == HISTORICAL_BREADTH_SUITE_ID
        else ""
    )
    return (
        f"## {heading} — top 10\n\n"
        f"Complete `{suite_id}` runs using `canonical-breadth`, ranked by median score across "
        "lgtmaybe versions. "
        "Where measured, the score is balanced F0.5 multiplied by `completeness`, the share "
        "of review lenses that returned parseable findings after lgtmaybe's retries. "
        "Successful reflection and other non-finding stages are excluded. "
        f"{correction}Scores are not comparable "
        f"with long horizon. {caveat}\n\n"
        "| date | provider | model | lgtmaybe | score | est. cost / small PR | "
        "completeness | balanced recall | precision | false positives | clean pass | "
        "adjudication | audit | settings |\n"
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|\n"
        + "\n".join(rows)
        + "\n"
        + _cost_note([run.raw for run in runs])
    )


def _completeness_label(value: float | None) -> str:
    """The completeness factor, or an em dash when the run does not report calls.

    Distinct from `100%`: an unmeasured run is not a complete one, and the score
    beside it was left unscaled.
    """
    return "—" if value is None else f"{value * 100:.1f}%"


def _audit_label(raw: dict[str, Any]) -> str:
    states = {
        observation.get("audit", {}).get("state", "unsupported")
        for observation in raw.get("observations", [])
    }
    if states and states <= {"completed"}:
        return "yes"
    if states & {"completed", "partial", "interrupted", "failed", "malformed"}:
        return "partial"
    return "no"


def _true_positive_median(repeats: list[RepeatMetrics]) -> Range:
    values = [float(repeat.score.caught) for repeat in repeats]
    return Range(float(median(values)), min(values), max(values))


def _is_long_horizon_canonical(raw: dict[str, Any], suite_id: str = LONG_HORIZON_SUITE_ID) -> bool:
    return (
        raw.get("status", COMPLETE) == COMPLETE
        and _stored_suite(raw) == suite_id
        and _stored_profile(raw) == LONG_HORIZON_PROFILE_ID
        and raw.get("configuration", {}).get("full_corpus", False)
        and not any(observation.get("failures", 0) for observation in raw.get("observations", []))
    )


def _context_case_metrics(raw: dict[str, Any]) -> list[dict[str, Any]]:
    case_order: list[str] = []
    observations_by_case: dict[str, list[dict[str, Any]]] = {}
    for observation in raw.get("observations", []):
        case = str(observation.get("case", ""))
        if case not in observations_by_case:
            case_order.append(case)
        observations_by_case.setdefault(case, []).append(observation)
    rows: list[dict[str, Any]] = []
    for case in case_order:
        repeats = observations_by_case[case]
        planted = len(parse_case(repeats[0]["ground_truth"]).expected)
        if planted:
            scores = [_score_observation(raw, obs) for obs in repeats]
            recall: float | None = median(score.recall for score in scores)
            precision = median(score.precision for score in scores)
        else:
            recall = None
            precision = median(1.0 if not obs["findings"] else 0.0 for obs in repeats)
        rows.append(
            {
                "case": case,
                "recall": recall,
                "precision": precision,
                "findings": median(float(len(obs["findings"])) for obs in repeats),
                "input_tokens": int(median(int(obs["input_tokens"]) for obs in repeats)),
                "output_tokens": int(median(int(obs["output_tokens"]) for obs in repeats)),
                "truncated": bool(
                    any(obs.get("truncation_lenses") for obs in repeats)
                    or any(
                        call.get("truncated") for obs in repeats for call in obs.get("calls", [])
                    )
                ),
                "wall_seconds": median(float(obs["wall_seconds"]) for obs in repeats),
            }
        )
    return rows


def _handles_large_prs(raw: dict[str, Any]) -> bool:
    """Whether the run's median recall reaches the pass mark in every case with bugs."""
    recalls = [row["recall"] for row in _context_case_metrics(raw) if row["recall"] is not None]
    return bool(recalls) and min(recalls) >= LARGE_PR_PASS_RECALL


def _coverage_order(
    coverage: dict[str, Any], false_positives: float, cost: dict[str, Any] | None
) -> tuple[float, ...]:
    """Order passing runs by gaps caught, then fewer false alarms and lower cost."""
    if not coverage.get("handles_large_prs"):
        return (0,) if coverage else ()
    return (1, coverage["test_gaps"], -false_positives, -cost["usd"] if cost else float("-inf"))


def _render_context_scaling(
    raw_runs: list[dict[str, Any]], suite_id: str = LONG_HORIZON_SUITE_ID
) -> str | None:
    """Render model metrics for complete canonical context-scaling runs."""
    eligible = [raw for raw in raw_runs if _is_long_horizon_canonical(raw, suite_id)]
    if not eligible:
        return None
    ordered = sorted(
        eligible,
        key=lambda item: (
            str(item["configuration"].get("model", "")),
            str(item["timestamp"]),
            str(item.get("run_id", "")),
        ),
    )
    summaries: list[tuple[dict[str, Any], ScoredRun, AggregateMetrics]] = []
    for raw in ordered:
        scored = _score_run(raw)
        metrics = aggregate_repeats(scored.repeats)
        summaries.append((raw, scored, metrics))
    coverage = suite_id == COVERAGE_LONG_HORIZON_SUITE_ID
    has_pass_mark = coverage or suite_id == LONG_CHAIN_LONG_HORIZON_SUITE_ID
    summary_rows: list[str] = []
    ranked = sorted(
        summaries,
        key=lambda item: (
            *_coverage_order(
                item[1].coverage, item[2].false_positives.median, item[0].get("_cost")
            ),
            item[2].score.median,
            str(item[0]["timestamp"]),
            str(item[0].get("run_id", "")),
        ),
        reverse=True,
    )[:README_RESULT_LIMIT]
    cost_labels = _cost_labels([(raw, metrics.score.median) for raw, _, metrics in ranked])
    for (raw, scored, metrics), cost_label in zip(ranked, cost_labels, strict=True):
        config = raw["configuration"]
        summary_rows.append(
            "| "
            + " | ".join(
                (
                    _iso_date(str(raw["timestamp"])),
                    str(config.get("provider", "")),
                    str(config.get("model", "")),
                    str(raw["lgtmaybe_version"]),
                    _score_label(metrics.score, len(scored.repeats)),
                    *(
                        [
                            "yes" if scored.coverage["handles_large_prs"] else "no",
                            f"{scored.coverage['test_gaps']:g}/8",
                        ]
                        if coverage
                        else ["yes" if _handles_large_prs(raw) else "no"]
                        if has_pass_mark
                        else []
                    ),
                    cost_label,
                    _completeness_label(metrics.completeness),
                    _median(metrics.recall, percent=True),
                    _median(metrics.precision, percent=True),
                    _count_median(_true_positive_median(scored.repeats)),
                    _count_median(metrics.false_positives),
                )
            )
            + " |"
        )
    summary_header = (
        "| date | provider | model | lgtmaybe | score | "
        + ("handles large PRs | " if has_pass_mark else "")
        + ("test gaps caught | " if coverage else "")
        + "est. cost / 1k lines | "
        "completeness | recall | precision | true positives | false positives |\n"
        "|---|---|---|---|---:|"
        + ("---|" if has_pass_mark else "")
        + ("---:|" if coverage else "")
        + "---:|---:|---:|---:|---:|---:|\n"
    )
    heading = {
        VALIDATED_LONG_HORIZON_SUITE_ID: "Validated long horizon",
        BROADENED_LONG_HORIZON_SUITE_ID: "Validated long horizon with broadened targets",
        CROSS_FILE_LONG_HORIZON_SUITE_ID: "Validated long horizon with cross-file bugs",
        COVERAGE_LONG_HORIZON_SUITE_ID: "Validated long horizon with test coverage",
        LONG_CHAIN_LONG_HORIZON_SUITE_ID: "Validated long horizon with longer bug chains",
    }.get(suite_id, "Historical long horizon")
    caveat = (
        "Scores are not comparable with breadth."
        if suite_id in CURRENT_LONG_HORIZON_SUITE_IDS
        else "Scores are not comparable with breadth. Historical cases include unplanted "
        "threshold changes; their ranking is archival."
    )
    pass_mark = (
        " A model handles large PRs when it finds at least 6 of the 8 planted bugs at every diff "
        "size. Among those that do, compare false positives and cost."
        if has_pass_mark
        else ""
    )
    ordering = "ranked by median score across lgtmaybe versions"
    targets = "32 planted bugs in four cases"
    if coverage:
        ordering = (
            "ranked first by passing, then among passing runs by more test gaps caught, "
            "fewer false positives and lower cost"
        )
        targets = "32 implementation bugs and eight test gaps across four cases"
        pass_mark = (
            " Passing requires at least six of eight implementation bugs at each size "
            "by median count. Test gaps never count toward this threshold."
        )
    correction = (
        "Historical scores were recalculated from unchanged raw evidence. "
        if suite_id == LONG_HORIZON_SUITE_ID
        else ""
    )
    return (
        f"## {heading} — top 10\n\n"
        f"Complete `{suite_id}` runs using `canonical-long-horizon`, {ordering}. "
        "Scores show the median across repeats; `(1 run)` marks a "
        "run recorded before the profile moved to three repeats, "
        "which is noisier. "
        f"Recall covers {targets}; a fifth case is clean. Where measured, "
        "the score is F0.5 multiplied by `completeness`, the share of review lenses that returned "
        f"parseable findings after lgtmaybe's retries. {correction}"
        f"{caveat}{pass_mark}\n\n"
        "### Model summary\n\n"
        + summary_header
        + "\n".join(summary_rows)
        + "\n"
        + _cost_note([raw for raw, _, _ in ranked])
    )


def build_dashboard_data(
    raw_runs: list[dict[str, Any]], adjudications: dict[str, str] | None = None
) -> dict[str, Any]:
    """Build one deterministic, lossless-enough exploration model from stored runs."""
    rows: list[dict[str, Any]] = []
    for raw in sorted(
        raw_runs,
        key=lambda item: (
            str(item.get("timestamp", "")),
            str(item.get("run_id", "")),
            str(item.get("configuration", {}).get("model", "")),
        ),
        reverse=True,
    ):
        config = raw.get("configuration", {})
        suite = resolve_suite_id(str(config.get("suite", "legacy-v1")))
        profile = resolve_profile_id(str(config.get("profile", "legacy-v1")))
        status = str(raw.get("status", COMPLETE))
        focused = not bool(config.get("full_corpus", True))
        failed = any(observation.get("failures", 0) for observation in raw.get("observations", []))
        canonical = (
            status == COMPLETE
            and suite in CURRENT_BREADTH_SUITE_IDS
            and profile in CANONICAL_PROFILE_IDS
            and bool(config.get("profile_canonical", True))
            and not focused
            and not failed
        )
        metrics: dict[str, Any] | None = None
        if status == COMPLETE and raw.get("observations") and not failed:
            if suite in SUITE_SCORED_IDS:
                scored = _score_suite_run(raw, adjudications)
                aggregate = scored.aggregate
                classes = sorted(
                    {
                        name
                        for repeat in scored.repeats
                        for name in repeat.score.false_positive_classes
                    }
                )
                metrics = {
                    "score_kind": "balanced_f1",
                    "balanced_f1": aggregate.balanced_f1.median,
                    "score_min": aggregate.balanced_f1.minimum,
                    "score_max": aggregate.balanced_f1.maximum,
                    "repeats": len(scored.repeats),
                    "completeness": aggregate.completeness,
                    "stage_failures": stage_failures(raw["observations"]),
                    "balanced_recall": aggregate.balanced_recall.median,
                    "precision": aggregate.precision.median,
                    "false_positives": aggregate.false_positives.median,
                    "false_positive_classes": {
                        name: float(
                            median(
                                repeat.score.false_positive_classes.get(name, 0)
                                for repeat in scored.repeats
                            )
                        )
                        for name in classes
                    },
                    "clean_pass_rate": aggregate.clean_pass_rate.median,
                    "adjudication_coverage": aggregate.adjudication_coverage.median,
                    "true_positives": aggregate.true_positives.median,
                    "duplicates": aggregate.duplicates.median,
                    "unadjudicated": aggregate.unadjudicated.median,
                    "provisional": any(repeat.score.provisional for repeat in scored.repeats),
                    "per_language": {
                        name: value.median for name, value in aggregate.per_language.items()
                    },
                    "per_lens": {name: value.median for name, value in aggregate.per_lens.items()},
                    "call_completeness": aggregate.call_completeness,
                    "truncations": aggregate.truncations.median,
                    "truncation_lenses": list(aggregate.truncation_lenses),
                    "failures": aggregate.failures.median,
                    "input_tokens": aggregate.input_tokens.median,
                    "output_tokens": aggregate.output_tokens.median,
                    "reasoning_tokens": aggregate.reasoning_tokens.median,
                    "wall_seconds": aggregate.wall_seconds.median,
                }
            else:
                scored_legacy = _score_run(raw)
                aggregate_legacy = aggregate_repeats(scored_legacy.repeats)
                context_metrics = suite in {LONG_HORIZON_SUITE_ID, *CURRENT_LONG_HORIZON_SUITE_IDS}
                metrics = {
                    **scored_legacy.coverage,
                    "score_kind": "legacy_f1",
                    "balanced_f1": aggregate_legacy.score.median,
                    "score_min": aggregate_legacy.score.minimum,
                    "score_max": aggregate_legacy.score.maximum,
                    "repeats": len(scored_legacy.repeats),
                    "completeness": aggregate_legacy.completeness,
                    "stage_failures": stage_failures(raw["observations"]),
                    "balanced_recall": aggregate_legacy.recall.median,
                    "precision": aggregate_legacy.precision.median,
                    "false_positives": (
                        aggregate_legacy.false_positives.median if context_metrics else None
                    ),
                    "false_positive_classes": {},
                    "clean_pass_rate": None,
                    "adjudication_coverage": None,
                    "true_positives": (
                        _true_positive_median(scored_legacy.repeats).median
                        if context_metrics
                        else None
                    ),
                    "duplicates": None,
                    "unadjudicated": None,
                    "provisional": False,
                    "per_language": {},
                    "per_lens": {
                        name: value.median for name, value in scored_legacy.per_lens.items()
                    },
                    "call_completeness": aggregate_legacy.call_completeness,
                    "truncations": aggregate_legacy.truncations.median,
                    "truncation_lenses": list(aggregate_legacy.truncation_lenses),
                    "failures": aggregate_legacy.failures.median,
                    "input_tokens": aggregate_legacy.input_tokens.median,
                    "output_tokens": aggregate_legacy.output_tokens.median,
                    "reasoning_tokens": aggregate_legacy.reasoning_tokens.median,
                    "wall_seconds": aggregate_legacy.wall_seconds.median,
                }
        run_id = raw.get("run_id") or ":".join(
            (
                "legacy",
                str(raw.get("timestamp", "")),
                str(config.get("provider", "")),
                str(config.get("model", "")),
            )
        )
        rows.append(
            {
                "run_id": run_id,
                "raw_path": raw.get("_source_path"),
                "timestamp": raw.get("timestamp"),
                "date": _iso_date(str(raw.get("timestamp", ""))),
                "suite": suite,
                "profile": profile,
                "lgtmaybe_version": raw.get("lgtmaybe_version", "unknown"),
                "comparison_key": f"{suite} / {profile} / {raw.get('lgtmaybe_version', 'unknown')}",
                "provider": config.get("provider"),
                "model": config.get("model"),
                "status": status,
                "focused": focused,
                "canonical": canonical or bool(metrics and "test_gaps" in metrics),
                "audit": _audit_label(raw),
                "audit_paths": sorted(
                    {
                        path
                        for observation in raw.get("observations", [])
                        if isinstance((audit := observation.get("audit")), dict)
                        and isinstance((path := audit.get("path")), str)
                    }
                ),
                "settings": _settings(config),
                "metrics": metrics,
                "cost": raw.get("_cost"),
                "context_cases": (
                    _context_case_metrics(raw)
                    if any(
                        _is_long_horizon_canonical(raw, suite_id)
                        for suite_id in (LONG_HORIZON_SUITE_ID, *CURRENT_LONG_HORIZON_SUITE_IDS)
                    )
                    else []
                ),
            }
        )
    ranked = [row for row in rows if "test_gaps" in (row["metrics"] or {})]
    ranked.sort(
        key=lambda row: (
            *_coverage_order(row["metrics"], row["metrics"]["false_positives"], row["cost"]),
            row["metrics"]["balanced_f1"],
        ),
        reverse=True,
    )
    for rank, row in enumerate(ranked, 1):
        row["metrics"]["coverage_rank"] = rank
    return {"schema_version": 1, "runs": rows}


def render_dashboard(data: dict[str, Any]) -> str:
    serialized = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    serialized = serialized.replace("</", "<\\/")
    template = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>lgtmaybe benchmark explorer</title>
  <style>
    :root { color-scheme: light dark; font-family: system-ui, sans-serif; }
    body { margin: 0 auto; max-width: 96rem; padding: 1.5rem; }
    h1 { margin-bottom: .25rem; }
    .filters { display: grid; gap: .75rem; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); margin: 1.5rem 0; }
    label { display: grid; gap: .25rem; font-weight: 600; }
    input, select, button { font: inherit; padding: .45rem; }
    .table-wrap { overflow-x: auto; }
    table { border-collapse: collapse; min-width: 80rem; width: 100%; }
    th, td { border-bottom: 1px solid currentColor; padding: .55rem; text-align: left; }
    th button { background: none; border: 0; color: inherit; cursor: pointer; font-weight: 700; padding: 0; }
    td.numeric { text-align: right; }
    .muted { opacity: .75; }
  </style>
</head>
<body>
  <main>
    <h1>lgtmaybe benchmark explorer</h1>
    <p class="muted">Every stored run remains visible. Historical breadth and long-horizon scores are archival; validated suites have separate rankings.</p>
    <p><a href="../RESULTS.md">Open the complete Markdown results</a></p>
    <section class="filters" aria-label="Result filters">
      <label>Search model or provider<input id="search" type="search"></label>
      <label>Suite<select id="suite"><option value="">All suites</option></select></label>
      <label>Profile<select id="profile"><option value="">All profiles</option></select></label>
      <label>lgtmaybe version<select id="version"><option value="">All versions</option></select></label>
      <label>Provider<select id="provider"><option value="">All providers</option></select></label>
      <label>Language<select id="language"><option value="">All languages</option></select></label>
      <label>Lens<select id="lens"><option value="">All lenses</option></select></label>
      <label>Audit<select id="audit"><option value="">All audit states</option></select></label>
    </section>
    <p id="result-count" aria-live="polite"></p>
    <div class="table-wrap">
      <table id="results-table">
        <thead><tr>
          <th aria-sort="none"><button type="button" data-sort="date" data-type="text">Date</button></th>
          <th aria-sort="none"><button type="button" data-sort="provider" data-type="text">Provider</button></th>
          <th aria-sort="none"><button type="button" data-sort="model" data-type="text">Model</button></th>
          <th aria-sort="none"><button type="button" data-sort="suite" data-type="text">Suite</button></th>
          <th aria-sort="none"><button type="button" data-sort="profile" data-type="text">Profile</button></th>
          <th aria-sort="none"><button type="button" data-sort="lgtmaybe_version" data-type="text">lgtmaybe</button></th>
          <th aria-sort="none"><button type="button" data-sort="balanced_f1" data-type="number">Score</button></th>
          <th aria-sort="none"><button type="button" data-sort="cost_lines" data-type="number">Est. cost / 1k lines</button></th>
          <th aria-sort="none"><button type="button" data-sort="cost_pr" data-type="number">Est. cost / small PR</button></th>
          <th aria-sort="none"><button type="button" data-sort="completeness" data-type="number">Completeness</button></th>
          <th aria-sort="none"><button type="button" data-sort="call_completeness" data-type="number">Call completeness</button></th>
          <th aria-sort="none"><button type="button" data-sort="balanced_recall" data-type="number">Recall</button></th>
          <th aria-sort="none"><button type="button" data-sort="precision" data-type="number">Precision</button></th>
          <th aria-sort="none"><button type="button" data-sort="true_positives" data-type="number">True positives</button></th>
          <th aria-sort="none"><button type="button" data-sort="false_positives" data-type="number">False positives</button></th>
          <th aria-sort="none"><button type="button" data-sort="clean_pass_rate" data-type="number">Clean pass</button></th>
          <th aria-sort="none"><button type="button" data-sort="audit" data-type="text">Audit</button></th>
          <th aria-sort="none"><button type="button" data-sort="status" data-type="text">Status</button></th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
    <h2>Context case detail</h2>
    <div class="table-wrap">
      <table id="context-case-table">
        <thead><tr>
          <th>Date</th><th>Provider</th><th>Model</th><th>Case</th><th>Recall</th><th>Precision</th><th>Findings</th>
          <th>Input tokens</th><th>Output tokens</th><th>Truncated</th><th>Wall (s)</th>
        </tr></thead>
        <tbody></tbody>
      </table>
    </div>
    <noscript><p>JavaScript is disabled. Use <a href="../RESULTS.md">RESULTS.md</a> for every stored result.</p></noscript>
  </main>
  <script id="benchmark-data" type="application/json">__DATA__</script>
  <script>
    const runs = JSON.parse(document.querySelector('#benchmark-data').textContent).runs;
    const controls = Object.fromEntries(['search','suite','profile','version','provider','language','lens','audit'].map(id => [id, document.getElementById(id)]));
    let sortKey = 'balanced_f1';
    let sortDirection = -1;
    const metric = (run, key) => run.metrics && run.metrics[key] != null ? run.metrics[key] : null;
    const costUnits = {cost_lines: '1k lines', cost_pr: 'small PR'};
    const cost = (run, key) => run.cost?.unit === costUnits[key] ? run.cost.usd : null;
    const value = (run, key) => key in costUnits ? cost(run, key) : key in run ? run[key] : metric(run, key);
    const usd = (run, key) => cost(run, key) == null ? '—' : `<span title="Priced as ${escapeHtml(run.cost.listing)} on ${escapeHtml(run.cost.price_date)}">$${cost(run, key) >= 1 ? cost(run, key).toFixed(2) : Number(cost(run, key).toPrecision(2))}</span>`;
    const text = value => value == null ? '—' : String(value);
    const percent = value => value == null ? '—' : `${(value * 100).toFixed(1)}%`;
    const score = run => {
      const m = run.metrics;
      if (!m || m.balanced_f1 == null) return '—';
      return `${percent(m.balanced_f1)}${m.repeats === 1 ? ' (1 run)' : ''}`;
    };
    const escapeHtml = value => text(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
    function addOptions(control, values) {
      [...new Set(values.filter(Boolean))].sort().forEach(value => control.add(new Option(value, value)));
    }
    addOptions(controls.suite, runs.map(run => run.suite));
    addOptions(controls.profile, runs.map(run => run.profile));
    addOptions(controls.version, runs.map(run => run.lgtmaybe_version));
    addOptions(controls.provider, runs.map(run => run.provider));
    addOptions(controls.audit, runs.map(run => run.audit));
    addOptions(controls.language, runs.flatMap(run => Object.keys(run.metrics?.per_language || {})));
    addOptions(controls.lens, runs.flatMap(run => Object.keys(run.metrics?.per_lens || {})));
    function visible(run) {
      const query = controls.search.value.trim().toLowerCase();
      return (!query || `${run.model} ${run.provider}`.toLowerCase().includes(query))
        && (!controls.suite.value || run.suite === controls.suite.value)
        && (!controls.profile.value || run.profile === controls.profile.value)
        && (!controls.version.value || run.lgtmaybe_version === controls.version.value)
        && (!controls.provider.value || run.provider === controls.provider.value)
        && (!controls.audit.value || run.audit === controls.audit.value)
        && (!controls.language.value || controls.language.value in (run.metrics?.per_language || {}))
        && (!controls.lens.value || controls.lens.value in (run.metrics?.per_lens || {}));
    }
    function compare(a, b) {
      if (controls.suite.value && sortKey === 'balanced_f1' && (a.metrics?.coverage_rank || b.metrics?.coverage_rank)) {
        return ((b.metrics?.coverage_rank ?? Infinity) - (a.metrics?.coverage_rank ?? Infinity)) * sortDirection;
      }
      const left = value(a, sortKey);
      const right = value(b, sortKey);
      if (left == null && right == null) return 0;
      if (left == null) return 1;
      if (right == null) return -1;
      if (typeof left === 'number' && typeof right === 'number') return (left - right) * sortDirection;
      return String(left).localeCompare(String(right), undefined, {numeric: true}) * sortDirection;
    }
    function render() {
      const filtered = runs.filter(visible).sort(compare);
      document.querySelector('#result-count').textContent = `${filtered.length} result${filtered.length === 1 ? '' : 's'}`;
      document.querySelector('#results-table tbody').innerHTML = filtered.map(run => `<tr>
        <td>${escapeHtml(run.date)}</td><td>${escapeHtml(run.provider)}</td><td>${escapeHtml(run.model)}</td>
        <td>${escapeHtml(run.suite)}</td><td>${escapeHtml(run.profile)}</td><td>${escapeHtml(run.lgtmaybe_version)}</td>
        <td class="numeric">${score(run)}${run.metrics?.test_gaps == null ? '' : ` · #${escapeHtml(run.metrics.coverage_rank)} · ${run.metrics.handles_large_prs ? 'Pass' : 'Fail'} · Test gaps ${escapeHtml(run.metrics.test_gaps)}/8`}</td><td class="numeric">${usd(run, 'cost_lines')}</td><td class="numeric">${usd(run, 'cost_pr')}</td><td class="numeric">${percent(metric(run, 'completeness'))}</td>
        <td class="numeric">${percent(metric(run, 'call_completeness'))}</td>
        <td class="numeric">${percent(metric(run, 'balanced_recall'))}</td>
        <td class="numeric">${percent(metric(run, 'precision'))}</td><td class="numeric">${escapeHtml(metric(run, 'true_positives'))}</td>
        <td class="numeric">${escapeHtml(metric(run, 'false_positives'))}</td>
        <td class="numeric">${percent(metric(run, 'clean_pass_rate'))}</td><td>${escapeHtml(run.audit)}</td><td>${escapeHtml(run.status)}</td>
      </tr>`).join('');
      document.querySelector('#context-case-table tbody').innerHTML = filtered.flatMap(run =>
        (run.context_cases || []).map(caseMetric => `<tr>
          <td>${escapeHtml(run.date)}</td><td>${escapeHtml(run.provider)}</td><td>${escapeHtml(run.model)}</td><td>${escapeHtml(caseMetric.case)}</td>
          <td class="numeric">${percent(caseMetric.recall)}</td><td class="numeric">${percent(caseMetric.precision)}</td>
          <td class="numeric">${escapeHtml(caseMetric.findings)}</td><td class="numeric">${escapeHtml(caseMetric.input_tokens)}</td>
          <td class="numeric">${escapeHtml(caseMetric.output_tokens)}</td><td>${caseMetric.truncated ? 'yes' : 'no'}</td>
          <td class="numeric">${escapeHtml(caseMetric.wall_seconds)}</td>
        </tr>`)
      ).join('');
    }
    Object.values(controls).forEach(control => control.addEventListener('input', render));
    document.querySelectorAll('[data-sort]').forEach(button => button.addEventListener('click', () => {
      const next = button.dataset.sort;
      sortDirection = sortKey === next ? -sortDirection : (button.dataset.type === 'number' ? -1 : 1);
      sortKey = next;
      document.querySelectorAll('th[aria-sort]').forEach(header => header.setAttribute('aria-sort', 'none'));
      button.parentElement.setAttribute('aria-sort', sortDirection === 1 ? 'ascending' : 'descending');
      render();
    }));
    render();
  </script>
</body>
</html>
"""  # noqa: E501 - embedded dependency-free HTML, CSS, and JavaScript
    return template.replace("__DATA__", serialized)


def render_results(
    raw_runs: list[dict[str, Any]], adjudications: dict[str, str] | None = None
) -> str:
    if not raw_runs:
        return "No benchmark runs recorded.\n"
    complete = [raw for raw in raw_runs if raw.get("status", COMPLETE) == COMPLETE]
    validated_context = _render_context_scaling(raw_runs, VALIDATED_LONG_HORIZON_SUITE_ID)
    broadened_context = _render_context_scaling(raw_runs, BROADENED_LONG_HORIZON_SUITE_ID)
    cross_file = _render_context_scaling(raw_runs, CROSS_FILE_LONG_HORIZON_SUITE_ID)
    coverage_context = _render_context_scaling(raw_runs, COVERAGE_LONG_HORIZON_SUITE_ID)
    long_chain = _render_context_scaling(raw_runs, LONG_CHAIN_LONG_HORIZON_SUITE_ID)
    legacy = (broadened_context, validated_context or NO_VALIDATED_LONG_HORIZON)
    older = legacy if broadened_context else (validated_context,)
    context = (
        "\n".join(part for part in (coverage_context, long_chain, cross_file, *older) if part)
        or None
    )
    historical_context = _render_context_scaling(raw_runs)
    breadth = _render_breadth_canonical(raw_runs, adjudications)
    historical = _render_breadth_canonical(raw_runs, adjudications, HISTORICAL_BREADTH_SUITE_ID)
    architecture = _render_breadth_canonical(raw_runs, adjudications, ARCHITECTURE_BREADTH_SUITE_ID)
    issues = _render_breadth_canonical(raw_runs, adjudications, ISSUE_BREADTH_SUITE_ID)
    weakened = _render_breadth_canonical(raw_runs, adjudications, WEAKENED_TESTS_BREADTH_SUITE_ID)
    coverage = _render_breadth_canonical(raw_runs, adjudications, COVERAGE_BREADTH_SUITE_ID)
    harder = _render_breadth_canonical(raw_runs, adjudications, HARDER_BREADTH_SUITE_ID)
    newest_first = (issues, weakened, coverage, harder, architecture, breadth)
    current = "\n".join(part for part in newest_first if part) or (
        "## Validated breadth\n\nNo complete `breadth-validated` canonical runs yet.\n"
    )
    if any(part is not None for part in (historical, *newest_first)):
        sections = [current]
        if historical is not None:
            sections.append(historical)
        sections.append(context or NO_VALIDATED_LONG_HORIZON)
        if historical_context is not None:
            sections.append(historical_context)
        return "\n".join(sections)
    if not complete:
        return "No benchmark runs recorded.\n"
    full_runs = [
        raw
        for raw in complete
        if raw.get("configuration", {}).get("full_corpus", True)
        and _stored_suite(raw)
        not in {
            LONG_HORIZON_SUITE_ID,
            *CURRENT_LONG_HORIZON_SUITE_IDS,
            *SUITE_SCORED_IDS,
        }
        and not any(observation.get("failures", 0) for observation in raw["observations"])
    ]
    if not full_runs:
        if any(
            _stored_suite(raw) in CURRENT_BREADTH_SUITE_IDS | {HISTORICAL_BREADTH_SUITE_ID}
            for raw in raw_runs
        ):
            return "\n".join(part for part in (current, context, historical_context) if part)
        if context is None and historical_context is None:
            return "No full benchmark runs recorded.\n"
        return "\n".join(
            part
            for part in (
                context or NO_VALIDATED_LONG_HORIZON,
                historical_context,
            )
            if part is not None
        )
    runs = sorted(
        (_score_run(raw) for raw in full_runs),
        key=lambda run: (
            aggregate_repeats(run.repeats).score.median,
            str(run.raw["timestamp"]),
            str(run.raw.get("run_id", "")),
        ),
        reverse=True,
    )[:README_RESULT_LIMIT]
    header = (
        "| date | lgtmaybe version | provider | model | score | false positives | "
        + " | ".join(LENSES)
        + " | settings |\n"
    )
    rule = "|---|---|---|---|---:|---:|" + "---:|" * len(LENSES) + "---|\n"
    rows: list[str] = []
    for run in runs:
        raw, config = run.raw, run.raw["configuration"]
        metrics = aggregate_repeats(run.repeats)
        values: list[object] = [
            _iso_date(raw["timestamp"]),
            raw["lgtmaybe_version"],
            config["provider"],
            config["model"],
            _median(metrics.score, percent=True),
            _count_median(metrics.false_positives),
        ]
        values.extend(
            _median(run.per_lens[lens], percent=True) if lens in run.per_lens else "-"
            for lens in LENSES
        )
        values.append(_settings(config))
        rows.append("| " + " | ".join(str(value).replace("|", "\\|") for value in values) + " |")
    return (
        "Full-corpus runs only. Complete configuration and diagnostic evidence remain in "
        "`results/raw/`.\n\n## Per-lens recall\n\n" + header + rule + "\n".join(rows) + "\n"
    ) + ("" if context is None else "\n" + context)


def compare_diagnostic_runs(baseline: dict[str, Any], variant: dict[str, Any]) -> dict[str, Any]:
    """Compare one review setting using identical cases and model conditions."""
    first, second = baseline["configuration"], variant["configuration"]
    required = (
        "suite",
        "provider",
        "model",
        "cases",
        "repeats",
        "reasoning_effort",
        "max_tokens",
        "max_input_tokens",
        "concurrency",
        "timeout",
        "api_base",
    )
    if any(first.get(name) != second.get(name) for name in required) or baseline.get(
        "lgtmaybe_version"
    ) != variant.get("lgtmaybe_version"):
        raise ValueError(
            "diagnostic comparison requires the same version, model, cases, and other settings"
        )
    if baseline.get("status") != COMPLETE or variant.get("status") != COMPLETE:
        raise ValueError("diagnostic comparison requires complete runs")
    for raw in (baseline, variant):
        config = raw["configuration"]
        expected = {
            (case, repeat) for case in config["cases"] for repeat in range(1, config["repeats"] + 1)
        }
        observed = [(item["case"], item["repeat"]) for item in raw["observations"]]
        if len(observed) != len(expected) or set(observed) != expected:
            raise ValueError("diagnostic comparison requires one observation per case and repeat")
    settings = (
        "preset",
        "reflect",
        "recursive",
        "spec_review",
        "static_analysis",
        "mid_review_retrieval",
        "triage_model",
        "feature_completeness",
        "min_confidence",
        "drop_broad_findings",
    )
    changed = [name for name in settings if first.get(name) != second.get(name)]
    if len(changed) != 1:
        raise ValueError("diagnostic comparison requires exactly one changed review setting")

    def metrics(raw: dict[str, Any]) -> dict[str, float | None]:
        suite = resolve_suite_id(str(raw["configuration"]["suite"]))
        if suite in SUITE_SCORED_IDS:
            result = _score_suite_run(raw).aggregate
            values = {
                "recall": result.balanced_recall.median,
                "false_positives": result.false_positives.median,
                "completeness": result.completeness,
                "call_completeness": result.call_completeness,
                "input_tokens": result.input_tokens.median,
                "output_tokens": result.output_tokens.median,
                "wall_seconds": result.wall_seconds.median,
            }
        else:
            result_legacy = aggregate_repeats(_score_run(raw).repeats)
            values = {
                "recall": result_legacy.recall.median,
                "false_positives": result_legacy.false_positives.median,
                "completeness": result_legacy.completeness,
                "call_completeness": result_legacy.call_completeness,
                "input_tokens": result_legacy.input_tokens.median,
                "output_tokens": result_legacy.output_tokens.median,
                "wall_seconds": result_legacy.wall_seconds.median,
            }
        cost = raw.get("cost_usd")
        if not isinstance(cost, (int, float)):
            costs_by_repeat: dict[int, float] = {}
            for observation in raw["observations"]:
                observation_cost = observation.get("cost_usd")
                if not isinstance(observation_cost, (int, float)):
                    costs_by_repeat.clear()
                    break
                repeat = int(observation["repeat"])
                costs_by_repeat[repeat] = costs_by_repeat.get(repeat, 0.0) + observation_cost
            cost = median(costs_by_repeat.values()) if costs_by_repeat else None
        values["cost_usd"] = float(cost) if isinstance(cost, (int, float)) else None
        return values

    before, after = metrics(baseline), metrics(variant)

    def difference(left: float | None, right: float | None) -> float | None:
        return None if left is None or right is None else right - left

    return {
        "suite": resolve_suite_id(str(first["suite"])),
        "setting": changed[0],
        "baseline_run": baseline["run_id"],
        "variant_run": variant["run_id"],
        "metrics": {
            name: {
                "baseline": value,
                "variant": after[name],
                "delta": difference(value, after[name]),
            }
            for name, value in before.items()
        },
    }


def _pooled(
    scores: Sequence[CaseScore | SuiteScore], score_median: float, completeness: float | None
) -> dict[str, Any]:
    """Pool cases within each repeat, then take medians. Never use balanced recall here."""
    for score in scores:
        if isinstance(score, SuiteScore) and (
            score.unadjudicated or score.true_positives != score.caught
        ):
            raise ValueError("adjudication leaves findings without a one-to-one classification")
    pooled = {
        "tp": median(s.caught for s in scores),
        "fp": median(s.false_positives for s in scores),
        "fn": median(s.planted - s.caught for s in scores),
        "f2": median(5 * s.caught / (4 * s.planted + s.caught + s.false_positives) for s in scores),
    }
    return {"score": score_median, "completeness": completeness, "pooled": pooled}


def run_quality(
    raw: dict[str, Any], adjudications: dict[str, str] | None = None, *, pooled: bool = False
) -> dict[str, Any]:
    """Median recall, precision, false positives, clean pass rate and per-lens recall.

    Scored with the suite's leaderboard scorer, so the values mean what a published
    score means. The clean pass rate is the share of clean-case observations with
    no findings, per repeat.
    """
    suite = resolve_suite_id(str(raw["configuration"].get("suite", "legacy-v1")))
    extra: dict[str, Any] = {}
    if suite in SUITE_SCORED_IDS:
        scored_suite = _score_suite_run(raw, adjudications)
        aggregate = scored_suite.aggregate
        if pooled:
            extra = _pooled(
                [r.score for r in scored_suite.repeats],
                aggregate.balanced_f1.median,
                aggregate.completeness,
            )
        return {
            **extra,
            "recall": aggregate.balanced_recall.median,
            "precision": aggregate.precision.median,
            "false_positives": aggregate.false_positives.median,
            "clean_pass_rate": aggregate.clean_pass_rate.median,
            "per_lens": {lens: value.median for lens, value in aggregate.per_lens.items()},
        }
    scored = _score_run(raw)
    legacy = aggregate_repeats(scored.repeats)
    clean_rates: list[float] = []
    for repeat in sorted({int(observation["repeat"]) for observation in raw["observations"]}):
        clean = [
            not observation["findings"]
            for observation in raw["observations"]
            if int(observation["repeat"]) == repeat
            and not parse_case(observation["ground_truth"]).expected
        ]
        if clean:
            clean_rates.append(sum(clean) / len(clean))
    if pooled:
        extra = _pooled([r.score for r in scored.repeats], legacy.score.median, legacy.completeness)
    return {
        **scored.coverage,
        **extra,
        "recall": legacy.recall.median,
        "precision": legacy.precision.median,
        "false_positives": legacy.false_positives.median,
        "clean_pass_rate": median(clean_rates) if clean_rates else None,
        "per_lens": {lens: value.median for lens, value in sorted(scored.per_lens.items())},
    }


def render_detailed_results(data: dict[str, Any]) -> str:
    runs = [run for run in data["runs"] if run["status"] == COMPLETE]
    if not runs:
        return "No benchmark runs recorded.\n"

    def escaped(value: Any) -> str:
        return str(value).replace("|", "\\|")

    def percentage(value: Any) -> str:
        return "—" if value is None else f"{float(value) * 100:.1f}%"

    rows: list[str] = []
    context_case_rows: list[str] = []
    language_rows: list[str] = []
    lens_rows: list[str] = []
    false_positive_rows: list[str] = []
    stage_failure_rows: list[str] = []
    for run in runs:
        metrics = run["metrics"] or {}
        cost = run["cost"]
        raw_link = f"[raw]({run['raw_path']})" if isinstance(run.get("raw_path"), str) else "—"
        audit_links = (
            ", ".join(
                f"[trace {index}]({path})"
                for index, path in enumerate(run.get("audit_paths", []), start=1)
            )
            or "—"
        )
        rows.append(
            "| "
            + " | ".join(
                escaped(value)
                for value in (
                    run["date"],
                    run["provider"],
                    run["model"],
                    run["suite"],
                    run["profile"],
                    run["lgtmaybe_version"],
                    run["status"],
                    (
                        _score_label(
                            Range(
                                metrics["balanced_f1"], metrics["score_min"], metrics["score_max"]
                            ),
                            metrics["repeats"],
                        )
                        + (
                            f" · {'Pass' if metrics['handles_large_prs'] else 'Fail'}"
                            f" · test gaps {metrics['test_gaps']:g}/8"
                            if "test_gaps" in metrics
                            else ""
                        )
                        if metrics
                        else "—"
                    ),
                    f"{usd_label(cost['usd'])} / {cost['unit']}" if cost else "—",
                    cost["listing"] if cost else "—",
                    _completeness_label(metrics.get("completeness")),
                    _completeness_label(metrics.get("call_completeness")),
                    percentage(metrics.get("balanced_recall")),
                    percentage(metrics.get("precision")),
                    metrics.get("true_positives", "—"),
                    metrics.get("false_positives", "—"),
                    percentage(metrics.get("clean_pass_rate")),
                    percentage(metrics.get("adjudication_coverage")),
                    run["audit"],
                    raw_link,
                    audit_links,
                    run["settings"],
                )
            )
            + " |"
        )
        for case in run.get("context_cases", []):
            context_case_rows.append(
                "| "
                + " | ".join(
                    (
                        escaped(run["date"]),
                        escaped(run["provider"]),
                        escaped(run["model"]),
                        escaped(case["case"]),
                        percentage(case["recall"]),
                        percentage(case["precision"]),
                        f"{float(case['findings']):g}",
                        f"{int(case['input_tokens']):,}",
                        f"{int(case['output_tokens']):,}",
                        "yes" if case["truncated"] else "no",
                        f"{float(case['wall_seconds']):.1f}",
                    )
                )
                + " |"
            )
        for language, recall in sorted(metrics.get("per_language", {}).items()):
            language_rows.append(
                f"| {escaped(run['model'])} | {escaped(run['comparison_key'])} | "
                f"{escaped(language)} | {percentage(recall)} |"
            )
        for lens, recall in sorted(metrics.get("per_lens", {}).items()):
            lens_rows.append(
                f"| {escaped(run['model'])} | {escaped(run['comparison_key'])} | "
                f"{escaped(lens)} | {percentage(recall)} |"
            )
        for classification, count in sorted(metrics.get("false_positive_classes", {}).items()):
            false_positive_rows.append(
                f"| {escaped(run['model'])} | {escaped(run['comparison_key'])} | "
                f"{escaped(classification)} | {escaped(count)} |"
            )
        for stage, count in sorted(metrics.get("stage_failures", {}).items()):
            stage_failure_rows.append(
                f"| {escaped(run['model'])} | {escaped(run['comparison_key'])} | "
                f"{escaped(stage)} | {count} |"
            )

    sections = [
        "## All stored runs\n\n"
        "Canonical, diagnostic, focused, and legacy completed runs are retained here. "
        "Historical `breadth` and `long-horizon` scores were recalculated from unchanged raw "
        "evidence and are archival because their corpora have known validation issues. "
        "Ranked tables compare runs of one suite and profile across lgtmaybe versions; "
        "the suite and profile columns identify what each run measured.\n\n"
        "| date | provider | model | suite | profile | lgtmaybe | status | score | est. cost | "
        "priced as | completeness | call completeness | balanced recall | precision | "
        "true positives | false positives | clean pass | adjudication | audit | raw | traces | "
        "settings |\n"
        "|---|---|---|---|---|---|---|---:|---:|---|"
        + "---:|" * 8
        + "---|---|---|---|\n"
        + "\n".join(rows)
        + "\n"
    ]
    if context_case_rows:
        sections.append(
            "\n## Context case detail\n\n"
            "| date | provider | model | case | recall | precision | findings | input tokens | "
            "output tokens | truncated | wall (s) |\n"
            "|---|---|---|---|---:|---:|---:|---:|---:|---|---:|\n"
            + "\n".join(context_case_rows)
            + "\n"
        )
    if stage_failure_rows:
        sections.append(
            "\n## Non-review stage failures\n\n"
            "| model | comparison key | stage | failures |\n|---|---|---|---:|\n"
            + "\n".join(stage_failure_rows)
            + "\n"
        )
    if language_rows:
        sections.append(
            "\n## Per-language recall\n\n"
            "| model | comparison key | language | recall |\n|---|---|---|---:|\n"
            + "\n".join(language_rows)
            + "\n"
        )
    if lens_rows:
        sections.append(
            "\n## Per-lens recall\n\n"
            "| model | comparison key | lens | recall |\n|---|---|---|---:|\n"
            + "\n".join(lens_rows)
            + "\n"
        )
    if false_positive_rows:
        sections.append(
            "\n## False-positive classes\n\n"
            "| model | comparison key | class | median count |\n|---|---|---|---:|\n"
            + "\n".join(false_positive_rows)
            + "\n"
        )
    return "".join(sections)


def _write_atomic(path: Path, content: str) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(content, encoding="utf-8", newline="\n")
    temporary.replace(path)


def _stored_raw_runs(root: Path) -> list[dict[str, Any]]:
    raw_dir = root / "results" / "raw"
    raw_runs: list[dict[str, Any]] = []
    if raw_dir.exists():
        for path in sorted(raw_dir.glob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8"))
            raw["_source_path"] = path.relative_to(root).as_posix()
            raw_runs.append(raw)
    return raw_runs


def _finding_adjudications(root: Path, raw_runs: list[dict[str, Any]]) -> dict[str, str]:
    history = load_adjudications(root, raw_runs)
    return {
        event.evidence_id: event.classification
        for event in history.current.values()
        if event.evidence_kind == "finding"
    }


def stored_finding_adjudications(root: Path, raw: dict[str, Any]) -> dict[str, str]:
    """The current finding adjudications the reports apply, with ``raw`` among the runs."""
    raw_runs = _stored_raw_runs(root)
    if not any(stored.get("run_id") == raw.get("run_id") for stored in raw_runs):
        raw_runs.append(raw)
    return _finding_adjudications(root, raw_runs)


def regenerate_reports(root: Path) -> None:
    raw_runs = _stored_raw_runs(root)
    adjudications = _finding_adjudications(root, raw_runs)
    _attach_costs(root, raw_runs)
    reported = [raw for raw in raw_runs if reported_version(raw)]
    rendered = render_results(reported, adjudications)
    dashboard_data = build_dashboard_data(raw_runs, adjudications)
    _write_atomic(
        root / "RESULTS.md",
        "# lgtmaybe benchmark results\n\n"
        "Generated by `bench report` from `results/raw/*.json`. Do not edit by hand.\n\n"
        + render_detailed_results(build_dashboard_data(reported, adjudications)),
    )
    readme_path = root / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    if START not in readme or END not in readme:
        raise ValueError("README.md is missing benchmark result markers")
    before, remainder = readme.split(START, 1)
    _, after = remainder.split(END, 1)
    _write_atomic(readme_path, f"{before}{START}\n{rendered.rstrip()}\n{END}{after}")
    dashboard = root / "dashboard"
    dashboard.mkdir(parents=True, exist_ok=True)
    _write_atomic(
        dashboard / "data.json",
        json.dumps(dashboard_data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )
    _write_atomic(dashboard / "index.html", render_dashboard(dashboard_data))
