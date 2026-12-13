"""Parsing of lgtmaybe review output and profile telemetry."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lgtmaybe_bench.scoring import Finding, parse_findings

TRUNCATION_MARKERS = ("truncat", "output_limit", "length", "max_tokens")


@dataclass(frozen=True, slots=True)
class ProfileCall:
    label: str
    batch: int
    attempts: int
    elapsed_seconds: float
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    cache_read_tokens: int
    cache_creation_tokens: int
    findings: int | None
    error: str | None
    truncated: bool


def _reported(value: str) -> str:
    """lgtmaybe renders `-` for a count it never received; that call still happened."""
    return "0" if value == "-" else value


def parse_review_output(stdout: str) -> tuple[tuple[Finding, ...], str, tuple[ProfileCall, ...]]:
    decoder = json.JSONDecoder()
    try:
        raw_findings, end = decoder.raw_decode(stdout.lstrip())
    except json.JSONDecodeError as exc:
        raise ValueError("lgtmaybe stdout did not start with valid JSON") from exc
    profile = stdout.lstrip()[end:].strip()
    calls: list[ProfileCall] = []
    columns: list[str] | None = None
    for line in profile.splitlines():
        stripped = line.strip()
        if stripped.startswith("call "):
            columns = stripped.split()
            continue
        if columns is None:
            continue
        fields = stripped.split(maxsplit=len(columns) - 1)
        if len(fields) != len(columns):
            continue
        values = dict(zip(columns, fields, strict=True))
        try:
            raw_error = values["error"]
            error = None if raw_error == "-" else raw_error
            raw_finding_count = values.get("findings")
            calls.append(
                ProfileCall(
                    label=values["call"],
                    batch=int(_reported(values["batch"])),
                    attempts=int(_reported(values["tries"])),
                    elapsed_seconds=float(_reported(values["elapsed"].removesuffix("s"))),
                    input_tokens=int(_reported(values["in_tok"])),
                    output_tokens=int(_reported(values["out_tok"])),
                    reasoning_tokens=int(_reported(values["think_tok"])),
                    cache_read_tokens=int(_reported(values["cache_rd"])),
                    cache_creation_tokens=int(_reported(values["cache_wr"])),
                    findings=(None if raw_finding_count in (None, "-") else int(raw_finding_count)),
                    error=error,
                    truncated=bool(
                        error and any(marker in error.casefold() for marker in TRUNCATION_MARKERS)
                    ),
                )
            )
        except (KeyError, ValueError):
            continue
    return parse_findings(raw_findings), profile, tuple(calls)


def parse_profile_json(path: Path) -> tuple[str, tuple[ProfileCall, ...], float | None]:
    if not path.is_file():
        raise ValueError("lgtmaybe profile JSON was not written")
    profile = path.read_text(encoding="utf-8")
    try:
        raw = json.loads(profile)
    except json.JSONDecodeError as exc:
        raise ValueError("lgtmaybe profile JSON was not valid JSON") from exc
    if not isinstance(raw, dict):
        raise ValueError("lgtmaybe profile JSON must be an object")
    if raw.get("schema_version") != 1:
        version = raw.get("schema_version")
        raise ValueError(f"unsupported lgtmaybe profile schema version: {version}")
    raw_calls = raw.get("calls")
    if not isinstance(raw_calls, list) or not raw_calls:
        raise ValueError("lgtmaybe profile JSON contained no calls")
    raw_cost = raw.get("total_cost_usd")
    if raw_cost is not None and (
        isinstance(raw_cost, bool)
        or not isinstance(raw_cost, int | float)
        or not math.isfinite(raw_cost)
        or raw_cost < 0
    ):
        raise ValueError("lgtmaybe profile total_cost_usd must be a non-negative number or null")

    def integer(call: dict[str, Any], field: str, *, nullable: bool = False) -> int | None:
        value = call.get(field)
        if value is None and nullable:
            return None
        if type(value) is not int:
            raise ValueError(f"lgtmaybe profile call field {field} must be an integer")
        return value

    calls: list[ProfileCall] = []
    for raw_call in raw_calls:
        if not isinstance(raw_call, dict):
            raise ValueError("lgtmaybe profile call must be an object")
        label = raw_call.get("label")
        elapsed = raw_call.get("elapsed")
        error = raw_call.get("error")
        if not isinstance(label, str) or not label:
            raise ValueError("lgtmaybe profile call field label must be a non-empty string")
        if isinstance(elapsed, bool) or not isinstance(elapsed, int | float):
            raise ValueError("lgtmaybe profile call field elapsed must be a number")
        if error is not None and not isinstance(error, str):
            raise ValueError("lgtmaybe profile call field error must be a string or null")
        reasoning_tokens = integer(raw_call, "reasoning_tokens", nullable=True)
        output_ceiling = integer(raw_call, "output_ceiling", nullable=True)
        findings = integer(raw_call, "findings", nullable=True)
        output_tokens = integer(raw_call, "output_tokens")
        assert output_tokens is not None
        calls.append(
            ProfileCall(
                label=label,
                batch=integer(raw_call, "batch") or 0,
                attempts=integer(raw_call, "attempts") or 0,
                elapsed_seconds=float(elapsed),
                input_tokens=integer(raw_call, "input_tokens") or 0,
                output_tokens=output_tokens,
                reasoning_tokens=reasoning_tokens or 0,
                cache_read_tokens=integer(raw_call, "cache_read_tokens") or 0,
                cache_creation_tokens=integer(raw_call, "cache_creation_tokens") or 0,
                findings=findings,
                error=error,
                truncated=bool(
                    (error and any(marker in error.casefold() for marker in TRUNCATION_MARKERS))
                    or (output_ceiling is not None and output_tokens >= output_ceiling)
                ),
            )
        )
    return profile, tuple(calls), None if raw_cost is None else float(raw_cost)
