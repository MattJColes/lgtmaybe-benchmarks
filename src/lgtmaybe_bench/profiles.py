"""Named benchmark profiles and their override resolution."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

CANONICAL_PROFILE_ID = "canonical-breadth"
LONG_HORIZON_PROFILE_ID = "canonical-long-horizon"
CANONICAL_MAX_TOKENS = 16_384
CANONICAL_REASONING_EFFORT = "low"


@dataclass(frozen=True, slots=True)
class ResolvedProfile:
    id: str
    base_profile_id: str
    schema_version: int
    canonical: bool
    repeats: int
    preset: str
    reasoning_effort: str | None
    max_tokens: int | None
    max_input_tokens: int
    reflect: bool
    recursive: bool
    spec_review: bool
    static_analysis: bool
    mid_review_retrieval: bool
    triage_model: str | None = None
    feature_completeness: bool = True
    # Canonical runs measure every lens unfiltered: newer lgtmaybe releases turn both filters on.
    min_confidence: int = 0
    drop_broad_findings: bool = False
    diagnostic_overrides: tuple[str, ...] = ()


def _profile(
    profile_id: str,
    *,
    canonical: bool = False,
    repeats: int = 1,
    preset: str = "fast",
    reasoning_effort: str | None = None,
    max_tokens: int | None = None,
    max_input_tokens: int = 100_000,
    schema_version: int = 1,
) -> ResolvedProfile:
    return ResolvedProfile(
        id=profile_id,
        base_profile_id=profile_id,
        schema_version=schema_version,
        canonical=canonical,
        repeats=repeats,
        preset=preset,
        reasoning_effort=reasoning_effort,
        max_tokens=max_tokens,
        max_input_tokens=max_input_tokens,
        reflect=True,
        recursive=True,
        spec_review=True,
        static_analysis=False,
        mid_review_retrieval=False,
        triage_model=None,
    )


PROFILES = {
    CANONICAL_PROFILE_ID: _profile(
        CANONICAL_PROFILE_ID,
        canonical=True,
        repeats=3,
        reasoning_effort=CANONICAL_REASONING_EFFORT,
        max_tokens=CANONICAL_MAX_TOKENS,
        schema_version=2,
    ),
    LONG_HORIZON_PROFILE_ID: _profile(
        LONG_HORIZON_PROFILE_ID, repeats=3, preset="full", schema_version=2
    ),
    "diagnostic-full-v1": _profile("diagnostic-full-v1", preset="full"),
    "diagnostic-4k-v1": _profile("diagnostic-4k-v1", max_tokens=4096),
    "diagnostic-large-diff-v1": _profile("diagnostic-large-diff-v1", max_input_tokens=20_000),
}


def get_profile(profile_id: str) -> ResolvedProfile:
    try:
        return PROFILES[profile_id]
    except KeyError as exc:
        raise ValueError(f"unknown profile: {profile_id}") from exc


def resolve_profile(profile_id: str, overrides: dict[str, Any]) -> ResolvedProfile:
    base = get_profile(profile_id)
    allowed = {
        "repeats",
        "preset",
        "reasoning_effort",
        "max_tokens",
        "max_input_tokens",
        "reflect",
        "recursive",
        "spec_review",
        "static_analysis",
        "mid_review_retrieval",
        "triage_model",
        "feature_completeness",
        "min_confidence",
        "drop_broad_findings",
    }
    unknown = sorted(overrides.keys() - allowed)
    if unknown:
        raise ValueError(f"unknown profile override(s): {', '.join(unknown)}")
    changed = tuple(sorted(key for key, value in overrides.items() if getattr(base, key) != value))
    if not changed:
        return base
    values = {key: overrides[key] for key in changed}
    return replace(
        base,
        **values,
        id="diagnostic-custom-v1",
        canonical=False,
        diagnostic_overrides=changed,
    )


def resolve_profile_args(args: Any) -> ResolvedProfile:
    override_names = (
        "repeats",
        "preset",
        "reasoning_effort",
        "max_tokens",
        "max_input_tokens",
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
    overrides = {
        name: value for name in override_names if (value := getattr(args, name, None)) is not None
    }
    return resolve_profile(getattr(args, "profile", CANONICAL_PROFILE_ID), overrides)
