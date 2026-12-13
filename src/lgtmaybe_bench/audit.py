"""Capture and storage of lgtmaybe audit traces."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class AuditCapture:
    state: str
    jsonl: str | None
    schema_versions: tuple[int, ...] = ()


def read_audit_trace(target: Path | None) -> AuditCapture:
    if target is None:
        return AuditCapture("unsupported", None)
    partial = target.with_name(f"{target.name}.partial")
    source = target if target.is_file() else partial if partial.is_file() else None
    if source is None:
        return AuditCapture("unavailable", None)
    serialized = source.read_text(encoding="utf-8")
    try:
        events = [json.loads(line) for line in serialized.splitlines()]
    except json.JSONDecodeError:
        return AuditCapture("malformed", serialized)
    if not events or not all(isinstance(event, dict) for event in events):
        return AuditCapture("malformed", serialized)
    versions = tuple(
        sorted(
            {
                version
                for event in events
                if isinstance((version := event.get("schema_version")), int)
            }
        )
    )
    terminal = events[-1]
    state = (
        str(terminal.get("status"))
        if terminal.get("event") == "run_finished" and terminal.get("status")
        else "partial"
    )
    return AuditCapture(state, serialized, versions)


def store_audit(root: Path, observation_id: str, capture: AuditCapture) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "state": capture.state,
        "schema_versions": list(capture.schema_versions),
        "path": None,
        "sha256": None,
    }
    if capture.jsonl is None:
        return metadata
    directory = root / "results" / "audit"
    directory.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^a-zA-Z0-9._-]+", "-", observation_id).strip("-")
    artifact = directory / f"{name}.jsonl.gz"
    compressed = gzip.compress(capture.jsonl.encode(), mtime=0)
    with artifact.open("xb") as stream:
        stream.write(compressed)
    metadata["path"] = artifact.relative_to(root).as_posix()
    metadata["sha256"] = hashlib.sha256(compressed).hexdigest()
    return metadata
