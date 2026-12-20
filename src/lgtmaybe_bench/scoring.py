"""Ground-truth parsing and deterministic benchmark scoring."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from statistics import median
from typing import Any

from lgtmaybe_bench.adjudication import ADJUDICATION_CLASSES

LINE_WINDOW = 3
PRECISION_WEIGHT = 0.25
SEVERITY_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
CORE_LANGUAGES = frozenset({"python", "typescript", "javascript", "rust", "dart", "java", "go"})


@dataclass(frozen=True, slots=True)
class Span:
    """An inclusive line range, in any file, that belongs to one planted defect."""

    file: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class CatalogEntry:
    label: str
    lens: str
    file: str
    line: int
    keywords: tuple[str, ...]
    severity_at_least: str | None = None
    # Other lines that are part of the same defect, such as the declaration a fix changes.
    alternate_lines: tuple[int, ...] = ()
    # Whole functions, possibly in other files, where a finding about this defect may anchor.
    spans: tuple[Span, ...] = ()
    # Suite corrections can require several independent kinds of textual evidence.
    evidence_patterns: tuple[re.Pattern[str], ...] = ()


@dataclass(frozen=True, slots=True)
class IncidentalFinding:
    """A verified exception that can never earn a catch."""

    span: Span
    evidence: tuple[str, ...]
    duplicate_of: str | None = None


@dataclass(frozen=True, slots=True)
class CaseTruth:
    name: str
    changed_file: str
    expected: tuple[CatalogEntry, ...]
    forbidden: tuple[CatalogEntry, ...]
    language: str | None = None
    clean: bool = False
    clean_trap: str | None = None
    # Real issues that were not planted: naming one in a title is neither right nor wrong.
    neutral: tuple[CatalogEntry, ...] = ()
    incidental: tuple[IncidentalFinding, ...] = ()


@dataclass(frozen=True, slots=True)
class Finding:
    file: str
    line: int
    severity: str
    title: str
    body: str
    raw: dict[str, Any]


@dataclass(frozen=True, slots=True)
class CaseScore:
    caught: int
    planted: int
    forbidden_hits: int
    unexpected: int
    adjudicable: int
    recall: float
    precision: float
    score: float
    clean: bool
    per_lens: dict[str, float]
    per_lens_counts: dict[str, tuple[int, int]]
    # Findings that repeat an already-caught defect; part of ``unexpected`` only when counted.
    duplicates: int = 0

    @property
    def false_positives(self) -> int:
        return self.forbidden_hits + self.unexpected


@dataclass(frozen=True, slots=True)
class SuiteObservation:
    case: CaseTruth
    findings: tuple[Finding, ...]


@dataclass(frozen=True, slots=True)
class SuiteScore:
    language_lens_cells: int
    caught: int
    planted: int
    balanced_recall: float
    true_positives: int
    false_positives: int
    false_positive_classes: dict[str, int]
    duplicates: int
    unadjudicated: int
    adjudication_coverage: float
    precision: float
    clean_pass_rate: float
    balanced_f1: float
    # Fraction of lenses that returned parseable findings, or None when the
    # run does not report its calls. Carried beside the score it scaled so a
    # reader can separate "scored low" from "barely ran".
    completeness: float | None
    provisional: bool
    per_language: dict[str, float]
    per_lens: dict[str, float]
    per_cell: dict[str, float]


@dataclass(frozen=True, slots=True)
class RepeatMetrics:
    score: CaseScore
    # Run-level, not per-case: see :func:`lens_completeness`.
    completeness: float | None
    wall_seconds: float
    wall_excluding_truncation_seconds: float
    truncation_lenses: tuple[str, ...]
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    failures: int
    call_completeness: float | None = None


@dataclass(frozen=True, slots=True)
class SuiteRepeatMetrics:
    score: SuiteScore
    wall_seconds: float
    wall_excluding_truncation_seconds: float
    truncation_lenses: tuple[str, ...]
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    failures: int
    call_completeness: float | None = None


@dataclass(frozen=True, slots=True)
class Range:
    median: float
    minimum: float
    maximum: float


@dataclass(frozen=True, slots=True)
class AggregateMetrics:
    recall: Range
    completeness: float | None
    precision: Range
    score: Range
    false_positives: Range
    wall_seconds: Range
    wall_excluding_truncation_seconds: Range
    truncations: Range
    input_tokens: Range
    output_tokens: Range
    reasoning_tokens: Range
    failures: Range
    truncation_lenses: tuple[str, ...]
    call_completeness: float | None = None


@dataclass(frozen=True, slots=True)
class SuiteAggregateMetrics:
    balanced_recall: Range
    completeness: float | None
    precision: Range
    balanced_f1: Range
    clean_pass_rate: Range
    adjudication_coverage: Range
    true_positives: Range
    false_positives: Range
    duplicates: Range
    unadjudicated: Range
    wall_seconds: Range
    wall_excluding_truncation_seconds: Range
    truncations: Range
    input_tokens: Range
    output_tokens: Range
    reasoning_tokens: Range
    failures: Range
    truncation_lenses: tuple[str, ...]
    per_language: dict[str, Range]
    per_lens: dict[str, Range]
    call_completeness: float | None = None


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _entry(data: Any, changed_file: str) -> CatalogEntry:
    if not isinstance(data, dict):
        raise ValueError("catalog entries must be objects")
    keywords = data.get("keywords")
    if (
        not isinstance(keywords, list)
        or not keywords
        or not all(isinstance(k, str) and k for k in keywords)
    ):
        raise ValueError("keywords must be a non-empty string list")
    line = data.get("line")
    if not isinstance(line, int) or isinstance(line, bool) or line < 1:
        raise ValueError("line must be a positive integer")
    severity = data.get("severity_at_least")
    if severity is not None and severity not in SEVERITY_ORDER:
        raise ValueError(f"invalid severity_at_least: {severity}")
    alternate = data.get("alternate_lines", [])
    if (
        not isinstance(alternate, list)
        or not all(isinstance(n, int) and not isinstance(n, bool) and n >= 1 for n in alternate)
        or line in alternate
        or len(set(alternate)) != len(alternate)
    ):
        raise ValueError(
            "alternate_lines must be distinct positive integers other than the catalogue line"
        )
    return CatalogEntry(
        label=_string(data.get("label"), "label"),
        lens=_string(data.get("lens"), "lens"),
        file=_string(data.get("file", changed_file), "file"),
        line=line,
        keywords=tuple(keywords),
        severity_at_least=severity,
        alternate_lines=tuple(alternate),
        spans=_spans(data.get("spans", [])),
    )


def _positive(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _spans(data: Any) -> tuple[Span, ...]:
    if not isinstance(data, list) or not all(
        isinstance(item, dict)
        and isinstance(item.get("file"), str)
        and item["file"]
        and _positive(item.get("start"))
        and _positive(item.get("end"))
        and item["start"] <= item["end"]
        for item in data
    ):
        raise ValueError("spans must be objects with a file and a positive start <= end")
    return tuple(Span(item["file"], item["start"], item["end"]) for item in data)


def parse_case(data: Any) -> CaseTruth:
    """Validate untrusted case metadata into a typed value."""
    if not isinstance(data, dict):
        raise ValueError("case must be an object")
    changed_file = _string(data.get("changed_file"), "changed_file")
    expected = data.get("expected")
    forbidden = data.get("forbidden", [])
    clean = data.get("clean", False)
    if not isinstance(clean, bool):
        raise ValueError("clean must be a boolean")
    if not isinstance(expected, list):
        raise ValueError("expected must be a list")
    if clean and expected:
        raise ValueError("clean case cannot declare expected findings")
    if not clean and not expected:
        raise ValueError("expected must be a non-empty list")
    if not isinstance(forbidden, list):
        raise ValueError("forbidden must be a list")
    language = data.get("language")
    if language is not None:
        language = _string(language, "language")
    clean_trap = data.get("clean_trap")
    if clean or clean_trap is not None:
        clean_trap = _string(clean_trap, "clean_trap")
    return CaseTruth(
        name=_string(data.get("name"), "name"),
        changed_file=changed_file,
        expected=tuple(_entry(item, changed_file) for item in expected),
        forbidden=tuple(_entry(item, changed_file) for item in forbidden),
        language=language,
        clean=clean,
        clean_trap=clean_trap,
    )


def parse_findings(data: Any) -> tuple[Finding, ...]:
    """Validate lgtmaybe's JSON findings array."""
    if not isinstance(data, list):
        raise ValueError("findings must be a JSON array")
    findings: list[Finding] = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("finding must be an object")
        line = item.get("line")
        severity = item.get("severity")
        if not isinstance(line, int) or isinstance(line, bool) or line < 1:
            raise ValueError("finding line must be a positive integer")
        if severity not in SEVERITY_ORDER:
            raise ValueError(f"invalid finding severity: {severity}")
        findings.append(
            Finding(
                file=_string(item.get("file", item.get("path")), "finding file"),
                line=line,
                severity=severity,
                title=_string(item.get("title"), "finding title"),
                body=str(item.get("body", item.get("explanation", ""))),
                raw=dict(item),
            )
        )
    return tuple(findings)


def _near(finding: Finding, entry: CatalogEntry) -> bool:
    file = finding.file.replace("\\", "/")
    in_span = any(
        file == span.file and span.start <= finding.line <= span.end for span in entry.spans
    )
    return in_span or (
        file == entry.file.replace("\\", "/")
        and any(
            abs(finding.line - line) <= LINE_WINDOW for line in (entry.line, *entry.alternate_lines)
        )
    )


def _matches(finding: Finding, entry: CatalogEntry) -> bool:
    text = f"{finding.title}\n{finding.body}".casefold()
    severity_ok = (
        entry.severity_at_least is None
        or SEVERITY_ORDER[finding.severity] >= SEVERITY_ORDER[entry.severity_at_least]
    )
    if not severity_ok or not _near(finding, entry):
        return False
    if entry.evidence_patterns:
        return all(pattern.search(text) for pattern in entry.evidence_patterns)
    return any(k.casefold() in text for k in entry.keywords)


def lens_completeness(observations: Iterable[dict[str, Any]]) -> float | None:
    """Fraction of review lenses that returned parseable findings, or None if unknown.

    Precision counts only findings that exist, so it cannot see a lens that
    returned nothing; recall can, but F0.5 weights it at half. Without this
    factor a run whose lenses mostly failed is scored on the few that survived —
    measured on the stored corpus, one run failed to parse 73.8% of its calls
    and still out-scored a run that found 24 planted bugs to its 14.

    lgtmaybe recovers a truncated call by retrying it at lower effort or
    splitting its batch, storing each attempt under the same lens label. A lens
    is therefore complete, per observation, when any of its calls returned
    findings; a lens whose every call failed still counts as lost. The cost of
    the failed attempts stays visible through :func:`call_completeness`.

    When no calls are reported the answer is None rather than 1.0, because an
    unmeasured run must not be scored as a complete one.
    """
    total = complete = 0
    for observation in observations:
        lenses: dict[str, bool] = {}
        for label, returned in _review_calls(observation):
            lenses[label] = lenses.get(label, False) or returned
        total += len(lenses)
        complete += sum(lenses.values())
    if total == 0:
        return None
    return complete / total


def call_completeness(observations: Iterable[dict[str, Any]]) -> float | None:
    """Fraction of review calls, including recovered attempts, that returned findings.

    Reported beside truncation and wall time to show attempts lost to looping;
    it does not scale the score (see :func:`lens_completeness`). A review call
    with a null count failed; `0` is a valid answer.
    """
    total = returned = 0
    for observation in observations:
        for _, ok in _review_calls(observation):
            total += 1
            returned += ok
    if total == 0:
        return None
    return returned / total


def _review_calls(observation: dict[str, Any]) -> Iterator[tuple[str, bool]]:
    """Yield (lens label, returned findings) for each finding-producing call.

    Non-finding stages such as reflection legitimately report a null finding
    count and are skipped. Nine stored runs predate the structured `calls`
    array, so their stderr `provider call` lines are read instead.
    """
    calls = observation.get("calls") or []
    if not calls:
        calls = []
        for line in (observation.get("stderr") or "").splitlines():
            if '"provider call"' not in line:
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get("message") == "provider call":
                calls.append(record)
    for call in calls:
        label = str(call.get("label", ""))
        if not _is_non_finding_stage(label):
            yield label, call.get("findings") is not None


# lgtmaybe 4.8 added the cross-file and duplicate checks, which run after the lenses and
# report no finding count. An unlisted stage would count as a lens that failed.
NON_FINDING_STAGES = frozenset(
    {"reflect", "triage", "cross-file-duplicate", "review-duplicates", "confirm-duplicate"}
)
NON_FINDING_STAGE_PREFIXES = ("repair:", "focus-", "verify-", "recheck-", "compare-")


def _is_non_finding_stage(label: str) -> bool:
    return label in NON_FINDING_STAGES or label.startswith(NON_FINDING_STAGE_PREFIXES)


def stage_failures(observations: Iterable[dict[str, Any]]) -> dict[str, int]:
    """Report failed non-finding stages without treating them as failed lenses."""
    failures: dict[str, int] = {}
    for observation in observations:
        for call in observation.get("calls") or []:
            label = str(call.get("label", ""))
            if _is_non_finding_stage(label) and call.get("error"):
                failures[label] = failures.get(label, 0) + 1
    return failures


def overall_score(recall: float, precision: float) -> float:
    """F0.5: PRECISION_WEIGHT is beta squared, weighting precision twice as heavily as recall."""
    denominator = PRECISION_WEIGHT * precision + recall
    if denominator == 0:
        return 0.0
    return (1 + PRECISION_WEIGHT) * precision * recall / denominator


def classify_case_findings(
    case: CaseTruth, findings: tuple[Finding, ...]
) -> list[tuple[str, int | None]]:
    """Each finding's class under :func:`score_case`, with the planted bug it caught.

    The class is ``true_positive``, ``duplicate``, ``forbidden``, ``neutral`` or
    ``unexpected``.
    Each planted bug is caught at most once, by the first finding that matches it;
    a later match is a ``duplicate``.
    """
    unmatched_expected = set(range(len(case.expected)))
    classes: list[tuple[str, int | None]] = []
    for finding in findings:
        expected_match = next(
            (
                index
                for index in sorted(unmatched_expected)
                if _matches(finding, case.expected[index])
            ),
            None,
        )
        if expected_match is not None:
            unmatched_expected.remove(expected_match)
            classes.append(("true_positive", expected_match))
        elif any(_matches(finding, entry) for entry in case.expected):
            classes.append(("duplicate", None))
        elif any(_matches(finding, entry) for entry in case.forbidden):
            classes.append(("forbidden", None))
        elif any(_matches(replace(finding, body=""), entry) for entry in case.neutral):
            classes.append(("neutral", None))
        else:
            classes.append(("unexpected", None))
    # An implementation-side observation can precede the credited test finding.
    if case.incidental:
        caught = {case.expected[i].label for _, i in classes if i is not None}
        for index, finding in enumerate(findings):
            if classes[index][0] == "unexpected":
                classes[index] = (_incidental_class(case, finding, caught), None)
    return classes


def _incidental_class(case: CaseTruth, finding: Finding, caught: set[str]) -> str:
    text = f"{finding.title}\n{finding.body}".casefold()
    for rule in case.incidental:
        span = rule.span
        if (
            finding.file.replace("\\", "/") != span.file
            or not span.start <= finding.line <= span.end
        ):
            continue
        if rule.duplicate_of is not None and rule.duplicate_of not in caught:
            continue
        if all(re.search(pattern, text) for pattern in rule.evidence):
            return "duplicate" if rule.duplicate_of else "neutral"
    return "unexpected"


def score_case(
    case: CaseTruth, findings: tuple[Finding, ...], *, count_duplicates: bool = True
) -> CaseScore:
    """Classify each finding once and count each planted bug once.

    With ``count_duplicates`` off, a repeat of an already-caught bug is neither a
    true nor a false positive.
    """
    unmatched_expected = set(range(len(case.expected)))
    caught_by_lens: dict[str, int] = {}
    forbidden_hits = unexpected = duplicates = 0
    adjudicable = len(findings)

    for classification, expected_match in classify_case_findings(case, findings):
        if expected_match is not None:
            entry = case.expected[expected_match]
            unmatched_expected.remove(expected_match)
            caught_by_lens[entry.lens] = caught_by_lens.get(entry.lens, 0) + 1
        elif classification == "forbidden":
            forbidden_hits += 1
        elif classification == "duplicate":
            duplicates += 1
            unexpected += int(count_duplicates)
            adjudicable -= int(not count_duplicates)
        elif classification == "neutral":
            adjudicable -= 1
        else:
            unexpected += 1

    caught = len(case.expected) - len(unmatched_expected)
    planted = len(case.expected)
    recall = caught / planted if planted else 0.0
    false_positives = forbidden_hits + unexpected
    precision = 1.0 if adjudicable == 0 else caught / (caught + false_positives)
    combined = overall_score(recall, precision)
    totals: dict[str, int] = {}
    for entry in case.expected:
        totals[entry.lens] = totals.get(entry.lens, 0) + 1
    per_lens = {lens: caught_by_lens.get(lens, 0) / total for lens, total in sorted(totals.items())}
    return CaseScore(
        caught=caught,
        planted=planted,
        forbidden_hits=forbidden_hits,
        unexpected=unexpected,
        adjudicable=adjudicable,
        recall=recall,
        precision=precision,
        score=combined,
        clean=forbidden_hits == 0,
        per_lens=per_lens,
        per_lens_counts={
            lens: (caught_by_lens.get(lens, 0), total) for lens, total in sorted(totals.items())
        },
        duplicates=duplicates,
    )


def classify_suite_findings(
    case: CaseTruth,
    findings: tuple[Finding, ...],
    adjudications: dict[str, str] | None = None,
    *,
    closed_world: bool = False,
) -> list[tuple[str, int | None]]:
    """Each finding's class under :func:`score_suite`, with the planted bug it caught.

    The class is ``true_positive``, ``duplicate``, ``forbidden``, ``unexpected_near``,
    ``clean_case``, ``neutral``, ``adjudicated``, ``invalid`` or ``unadjudicated``; a stored
    adjudication overrides the matcher. A planted bug is caught at most once. With
    ``closed_world``, a finding far from every entry is ``unexpected_far`` instead.
    """
    overrides = adjudications or {}
    matched_expected: set[int] = set()
    classes: list[tuple[str, int | None]] = []
    for finding in findings:
        matching_expected = [
            index for index, entry in enumerate(case.expected) if _matches(finding, entry)
        ]
        available_match = next(
            (index for index in matching_expected if index not in matched_expected), None
        )
        if not matching_expected and any(
            _matches(replace(finding, body=""), entry) for entry in case.neutral
        ):
            classification = "neutral"
        elif case.clean:
            classification = "clean_case"
        elif available_match is not None:
            classification = "true_positive"
        elif matching_expected:
            classification = "duplicate"
        elif any(_matches(finding, entry) for entry in case.forbidden):
            classification = "forbidden"
        elif any(_near(finding, entry) for entry in (*case.expected, *case.forbidden)):
            classification = "unexpected_near"
        else:
            classification = "unexpected_far" if closed_world else "unadjudicated"

        finding_id = finding.raw.get("finding_id")
        override = overrides.get(finding_id) if isinstance(finding_id, str) else None
        if override is not None:
            if override not in ADJUDICATION_CLASSES:
                raise ValueError(f"invalid adjudication classification: {override}")
            classification = {
                "true_positive": "true_positive",
                "false_positive": "adjudicated",
                "duplicate": "duplicate",
                "invalid_case_evidence": "invalid",
                "unadjudicated": "unadjudicated",
            }[override]

        caught_match = None
        if classification == "true_positive" and available_match is not None:
            matched_expected.add(available_match)
            caught_match = available_match
        classes.append((classification, caught_match))
    return classes


def _mean_by(values: dict[tuple[str, str], float], part: int) -> dict[str, float]:
    groups: dict[str, list[float]] = {}
    for cell, value in values.items():
        groups.setdefault(cell[part], []).append(value)
    return {key: sum(group) / len(group) for key, group in sorted(groups.items())}


def score_suite(
    observations: list[SuiteObservation],
    adjudications: dict[str, str] | None = None,
    completeness: float | None = None,
    *,
    strict: bool = False,
) -> SuiteScore:
    """Score one repeat with balanced core recall and explicit finding classifications.

    ``completeness`` scales the result by the share of lenses that returned
    parseable findings (see :func:`lens_completeness`). It is applied here rather
    than by the caller so one place decides what the score is. ``None`` means the
    run does not report its calls, and leaves the score unscaled. ``strict`` leaves
    duplicates out of precision and counts findings far from every entry as false positives.
    """
    overrides = adjudications or {}
    cell_totals: dict[tuple[str, str], int] = {}
    cell_caught: dict[tuple[str, str], int] = {}
    planted = caught = true_positives = unadjudicated = duplicates = 0
    false_classes = {
        "forbidden": 0,
        "clean_case": 0,
        "unexpected_near": 0,
        "duplicate": 0,
        "adjudicated": 0,
        **({"unexpected_far": 0} if strict else {}),
    }
    clean_cases = clean_passes = 0

    for observation in observations:
        case = observation.case
        planted += len(case.expected)
        classes = classify_suite_findings(
            case, observation.findings, overrides, closed_world=strict
        )
        if case.clean:
            clean_cases += 1
            clean_passes += all(classification == "neutral" for classification, _ in classes)
        for entry in case.expected:
            if case.language in CORE_LANGUAGES:
                cell = (case.language, entry.lens)
                cell_totals[cell] = cell_totals.get(cell, 0) + 1

        for classification, caught_match in classes:
            if classification == "true_positive":
                true_positives += 1
                if caught_match is not None:
                    caught += 1
                    entry = case.expected[caught_match]
                    if case.language in CORE_LANGUAGES:
                        cell = (case.language, entry.lens)
                        cell_caught[cell] = cell_caught.get(cell, 0) + 1
            elif classification == "unadjudicated":
                unadjudicated += 1
            elif classification == "duplicate":
                duplicates += 1
                false_classes["duplicate"] += int(not strict)
            elif classification not in {"invalid", "neutral"}:
                false_classes[classification] += 1

    cell_recall = {
        cell: cell_caught.get(cell, 0) / total for cell, total in sorted(cell_totals.items())
    }
    per_language, per_lens = _mean_by(cell_recall, 0), _mean_by(cell_recall, 1)
    balanced_recall = sum(cell_recall.values()) / len(cell_recall) if cell_recall else 1.0
    false_positives = sum(false_classes.values())
    precision_denominator = true_positives + false_positives
    precision = 1.0 if precision_denominator == 0 else true_positives / precision_denominator
    classified = precision_denominator
    coverage_denominator = classified + unadjudicated
    adjudication_coverage = 1.0 if coverage_denominator == 0 else classified / coverage_denominator
    balanced_f1 = overall_score(balanced_recall, precision)
    if completeness is not None:
        balanced_f1 *= completeness
    return SuiteScore(
        language_lens_cells=len(cell_recall),
        caught=caught,
        planted=planted,
        balanced_recall=balanced_recall,
        true_positives=true_positives,
        false_positives=false_positives,
        false_positive_classes=false_classes,
        duplicates=duplicates,
        unadjudicated=unadjudicated,
        adjudication_coverage=adjudication_coverage,
        precision=precision,
        clean_pass_rate=1.0 if clean_cases == 0 else clean_passes / clean_cases,
        balanced_f1=balanced_f1,
        completeness=completeness,
        provisional=unadjudicated > 0,
        per_language=per_language,
        per_lens=per_lens,
        per_cell={f"{language}/{lens}": value for (language, lens), value in cell_recall.items()},
    )


def _range(values: list[int | float]) -> Range:
    return Range(float(median(values)), float(min(values)), float(max(values)))


def _median_completeness(values: Iterable[float | None]) -> float | None:
    known = [value for value in values if value is not None]
    return median(known) if known else None


def aggregate_repeats(repeats: list[RepeatMetrics]) -> AggregateMetrics:
    """Summarise repeated configuration runs without hiding their range."""
    if not repeats:
        raise ValueError("at least one repeat is required")
    return AggregateMetrics(
        recall=_range([repeat.score.recall for repeat in repeats]),
        completeness=_median_completeness(repeat.completeness for repeat in repeats),
        precision=_range([repeat.score.precision for repeat in repeats]),
        score=_range([repeat.score.score for repeat in repeats]),
        false_positives=_range([repeat.score.false_positives for repeat in repeats]),
        wall_seconds=_range([repeat.wall_seconds for repeat in repeats]),
        wall_excluding_truncation_seconds=_range(
            [repeat.wall_excluding_truncation_seconds for repeat in repeats]
        ),
        truncations=_range([len(repeat.truncation_lenses) for repeat in repeats]),
        input_tokens=_range([repeat.input_tokens for repeat in repeats]),
        output_tokens=_range([repeat.output_tokens for repeat in repeats]),
        reasoning_tokens=_range([repeat.reasoning_tokens for repeat in repeats]),
        failures=_range([repeat.failures for repeat in repeats]),
        truncation_lenses=tuple(sorted({lens for r in repeats for lens in r.truncation_lenses})),
        call_completeness=_median_completeness(repeat.call_completeness for repeat in repeats),
    )


def aggregate_suite_repeats(repeats: list[SuiteRepeatMetrics]) -> SuiteAggregateMetrics:
    if not repeats:
        raise ValueError("at least one repeat is required")
    languages = sorted({language for repeat in repeats for language in repeat.score.per_language})
    lenses = sorted({lens for repeat in repeats for lens in repeat.score.per_lens})
    return SuiteAggregateMetrics(
        balanced_recall=_range([repeat.score.balanced_recall for repeat in repeats]),
        completeness=_median_completeness(repeat.score.completeness for repeat in repeats),
        precision=_range([repeat.score.precision for repeat in repeats]),
        balanced_f1=_range([repeat.score.balanced_f1 for repeat in repeats]),
        clean_pass_rate=_range([repeat.score.clean_pass_rate for repeat in repeats]),
        adjudication_coverage=_range([repeat.score.adjudication_coverage for repeat in repeats]),
        true_positives=_range([repeat.score.true_positives for repeat in repeats]),
        false_positives=_range([repeat.score.false_positives for repeat in repeats]),
        duplicates=_range([repeat.score.duplicates for repeat in repeats]),
        unadjudicated=_range([repeat.score.unadjudicated for repeat in repeats]),
        wall_seconds=_range([repeat.wall_seconds for repeat in repeats]),
        wall_excluding_truncation_seconds=_range(
            [repeat.wall_excluding_truncation_seconds for repeat in repeats]
        ),
        truncations=_range([len(repeat.truncation_lenses) for repeat in repeats]),
        input_tokens=_range([repeat.input_tokens for repeat in repeats]),
        output_tokens=_range([repeat.output_tokens for repeat in repeats]),
        reasoning_tokens=_range([repeat.reasoning_tokens for repeat in repeats]),
        failures=_range([repeat.failures for repeat in repeats]),
        truncation_lenses=tuple(
            sorted({lens for repeat in repeats for lens in repeat.truncation_lenses})
        ),
        per_language={
            language: _range(
                [
                    repeat.score.per_language[language]
                    for repeat in repeats
                    if language in repeat.score.per_language
                ]
            )
            for language in languages
        },
        per_lens={
            lens: _range(
                [repeat.score.per_lens[lens] for repeat in repeats if lens in repeat.score.per_lens]
            )
            for lens in lenses
        },
        call_completeness=_median_completeness(repeat.call_completeness for repeat in repeats),
    )


def effort_label(provider: str, effort: str | None) -> str:
    value = effort or "default"
    return f"{value} (thinking off)" if provider == "ollama" else value
