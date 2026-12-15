"""Append-only adjudication history for findings the matcher cannot classify."""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ADJUDICATION_CLASSES = frozenset(
    {"true_positive", "false_positive", "duplicate", "invalid_case_evidence", "unadjudicated"}
)


@dataclass(frozen=True, slots=True)
class AdjudicationEvent:
    event_id: str
    suite: str
    run_id: str
    observation_id: str
    repeat: int
    evidence_kind: str
    evidence_id: str
    classification: str
    reason: str
    adjudicator: str
    timestamp: str
    supersedes: str | None

    @property
    def identity(self) -> tuple[str, str, str, int, str, str]:
        return (
            self.suite,
            self.run_id,
            self.observation_id,
            self.repeat,
            self.evidence_kind,
            self.evidence_id,
        )


@dataclass(frozen=True, slots=True)
class AdjudicationHistory:
    events: tuple[AdjudicationEvent, ...]
    current: dict[tuple[str, str, str, int, str, str], AdjudicationEvent]


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _parse_adjudication(data: Any) -> AdjudicationEvent:
    if not isinstance(data, dict):
        raise ValueError("adjudication event must be an object")
    repeat = data.get("repeat")
    if not isinstance(repeat, int) or isinstance(repeat, bool) or repeat < 1:
        raise ValueError("adjudication repeat must be a positive integer")
    kind = _string(data.get("evidence_kind"), "evidence_kind")
    if kind not in {"candidate", "finding"}:
        raise ValueError(f"invalid evidence_kind: {kind}")
    classification = _string(data.get("classification"), "classification")
    if classification not in ADJUDICATION_CLASSES:
        raise ValueError(f"invalid adjudication classification: {classification}")
    supersedes = data.get("supersedes")
    if supersedes is not None:
        supersedes = _string(supersedes, "supersedes")
    return AdjudicationEvent(
        event_id=_string(data.get("event_id"), "event_id"),
        suite=_string(data.get("suite"), "suite"),
        run_id=_string(data.get("run_id"), "run_id"),
        observation_id=_string(data.get("observation_id"), "observation_id"),
        repeat=repeat,
        evidence_kind=kind,
        evidence_id=_string(data.get("evidence_id"), "evidence_id"),
        classification=classification,
        reason=_string(data.get("reason"), "reason"),
        adjudicator=_string(data.get("adjudicator"), "adjudicator"),
        timestamp=_string(data.get("timestamp"), "timestamp"),
        supersedes=supersedes,
    )


def append_adjudication(path: Path, event: dict[str, Any]) -> None:
    """Append one validated event without rewriting prior human judgments."""
    _parse_adjudication(event)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
        stream.flush()


def _valid_evidence(
    root: Path, raw_runs: list[dict[str, object]]
) -> set[tuple[str, str, str, int, str, str]]:
    identities: set[tuple[str, str, str, int, str, str]] = set()
    for raw in raw_runs:
        run_id = raw.get("run_id")
        configuration = raw.get("configuration")
        observations = raw.get("observations")
        if not isinstance(run_id, str) or not isinstance(configuration, dict):
            continue
        suite = configuration.get("suite", "legacy-v1")
        if not isinstance(suite, str) or not isinstance(observations, list):
            continue
        for observation in observations:
            if not isinstance(observation, dict):
                continue
            observation_id = observation.get("observation_id")
            repeat = observation.get("repeat")
            if not isinstance(observation_id, str) or not isinstance(repeat, int):
                continue
            for finding in observation.get("findings", []):
                if isinstance(finding, dict) and isinstance(finding.get("finding_id"), str):
                    identities.add(
                        (suite, run_id, observation_id, repeat, "finding", finding["finding_id"])
                    )
            audit = observation.get("audit")
            audit_path = audit.get("path") if isinstance(audit, dict) else None
            if not isinstance(audit_path, str):
                continue
            try:
                with gzip.open(root / audit_path, "rt", encoding="utf-8") as stream:
                    events = [json.loads(line) for line in stream]
            except (OSError, json.JSONDecodeError):
                continue
            for event in events:
                candidate_id = event.get("candidate_id") if isinstance(event, dict) else None
                if isinstance(candidate_id, str):
                    identities.add(
                        (suite, run_id, observation_id, repeat, "candidate", candidate_id)
                    )
    return identities


def load_adjudications(root: Path, raw_runs: list[dict[str, object]]) -> AdjudicationHistory:
    valid_evidence = _valid_evidence(root, raw_runs)
    directory = root / "results" / "adjudications"
    paths = sorted(directory.glob("*.jsonl")) if directory.is_dir() else []
    events: list[AdjudicationEvent] = []
    by_id: dict[str, AdjudicationEvent] = {}
    current: dict[tuple[str, str, str, int, str, str], AdjudicationEvent] = {}
    for path in paths:
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            try:
                event = _parse_adjudication(json.loads(line))
            except (json.JSONDecodeError, ValueError) as exc:
                raise ValueError(f"{path}:{line_number}: {exc}") from exc
            if event.event_id in by_id:
                raise ValueError(f"duplicate adjudication event_id: {event.event_id}")
            if event.identity not in valid_evidence:
                raise ValueError(f"unknown evidence identity: {event.evidence_id}")
            prior = by_id.get(event.supersedes) if event.supersedes else None
            if event.supersedes and prior is None:
                raise ValueError(f"unknown superseded adjudication: {event.supersedes}")
            if prior is not None and prior.identity != event.identity:
                raise ValueError("superseded adjudication has a different evidence identity")
            existing = current.get(event.identity)
            if existing is not None and existing.event_id != event.supersedes:
                raise ValueError(
                    f"adjudication for {event.evidence_id} must supersede current event"
                )
            events.append(event)
            by_id[event.event_id] = event
            current[event.identity] = event
    return AdjudicationHistory(tuple(events), current)
