"""Git case construction and lgtmaybe subprocess execution."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import time
from collections.abc import Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from lgtmaybe_bench.audit import AuditCapture, read_audit_trace, store_audit
from lgtmaybe_bench.corpus import FEATURE_COMPLETENESS, CorpusCase
from lgtmaybe_bench.profiles import (
    CANONICAL_PROFILE_ID,
    LONG_HORIZON_PROFILE_ID,
    resolve_profile_args,
)
from lgtmaybe_bench.review_output import ProfileCall, parse_profile_json, parse_review_output
from lgtmaybe_bench.scoring import Finding

RAW_IN_PROGRESS = "in_progress"
RAW_COMPLETE = "complete"
RAW_INELIGIBLE = "ineligible"
# Seconds to wait before re-probing a version that came back unknown (e.g. a network blip).
VERSION_PROBE_RETRY_DELAYS = (10, 30, 90)
# Seconds to wait before rerunning a review whose every call the provider rate-limited.
RATE_LIMIT_RETRY_DELAYS = (120, 300, 600)
FEATURE_COMPLETENESS_OPTION = "--feature-completeness"
MIN_CONFIDENCE_OPTION = "--min-confidence"
DROP_BROAD_FINDINGS_OPTION = "--drop-broad-findings"

# A full-corpus run under either of these profiles publishes a result only when every
# observation is failure-free, so it has nothing left to earn after its first failure.
FAIL_FAST_PROFILE_IDS = frozenset({CANONICAL_PROFILE_ID, LONG_HORIZON_PROFILE_ID})


@dataclass(frozen=True, slots=True)
class RunConfig:
    provider: str
    model: str
    reasoning_effort: str | None
    max_tokens: int | None
    max_input_tokens: int | None
    preset: str
    api_base: str | None
    concurrency: int
    timeout: int
    reflect: bool = True
    recursive: bool = True
    spec_review: bool = True
    static_analysis: bool = False
    mid_review_retrieval: bool = False
    triage_model: str | None = None
    # True or False when the release lists the option; "unsupported" when it predates the lens.
    feature_completeness: bool | str = True
    # The value passed when the release lists the option; "unsupported" when it predates it.
    min_confidence: int | str = 0
    drop_broad_findings: bool | str = False


@dataclass(frozen=True, slots=True)
class Observation:
    findings: tuple[Finding, ...]
    stdout: str
    stderr: str
    profile: str
    calls: tuple[ProfileCall, ...]
    wall_seconds: float
    wall_excluding_truncation_seconds: float
    exit_code: int
    timed_out: bool
    failures: int
    failure_class: str | None
    truncation_lenses: tuple[str, ...]
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    audit: AuditCapture
    cost_usd: float | None = None


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)


def build_case_repo(case_dir: Path, destination: Path) -> Path:
    """Build a two-commit repository and tag its clean base."""
    if destination.exists():
        raise ValueError(f"temporary repository already exists: {destination}")
    shutil.copytree(case_dir / "base", destination)
    _git(destination, "init", "-q")
    _git(destination, "config", "user.name", "lgtmaybe-bench")
    _git(destination, "config", "user.email", "bench@example.invalid")
    _git(destination, "add", ".")
    _git(destination, "commit", "-qm", "clean base")
    _git(destination, "tag", "bench-base")
    shutil.copytree(case_dir / "changed", destination, dirs_exist_ok=True)
    _git(destination, "add", "-A")
    _git(destination, "add", "--renormalize", ".")
    metadata = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))
    message = metadata.get("commit_message", f"plant {case_dir.name}")
    if not isinstance(message, str) or not message.strip():
        raise ValueError(f"{case_dir.name}: commit_message must be a non-empty string")
    _git(destination, "commit", "-qm", message)
    return destination


def _command(
    config: RunConfig,
    executable: list[str],
    audit_path: Path | None = None,
    profile_json_path: Path | None = None,
) -> list[str]:
    command = [
        *executable,
        "review",
        "--provider",
        config.provider,
        "--model",
        config.model,
        "--base",
        "bench-base",
        "--format",
        "json",
        "--profile",
        "--preset",
        config.preset,
        "--max-concurrency",
        str(config.concurrency),
        "--reflect" if config.reflect else "--no-reflect",
        "--recursive" if config.recursive else "--no-recursive",
        "--spec" if config.spec_review else "--no-spec",
        "--static-analysis" if config.static_analysis else "--no-static-analysis",
        ("--mid-review-retrieval" if config.mid_review_retrieval else "--no-mid-review-retrieval"),
    ]
    options = (
        ("--reasoning-effort", config.reasoning_effort),
        ("--max-tokens", config.max_tokens),
        ("--max-input-tokens", config.max_input_tokens),
        ("--api-base", config.api_base),
        ("--triage-model", config.triage_model),
    )
    for flag, value in options:
        if value is not None:
            command.extend((flag, str(value)))
    if isinstance(config.feature_completeness, bool):
        command.append(
            "--feature-completeness" if config.feature_completeness else "--no-feature-completeness"
        )
    if not isinstance(config.min_confidence, str):
        command.extend((MIN_CONFIDENCE_OPTION, str(config.min_confidence)))
    if isinstance(config.drop_broad_findings, bool):
        command.append(
            DROP_BROAD_FINDINGS_OPTION if config.drop_broad_findings else "--keep-broad-findings"
        )
    if audit_path is not None:
        command.extend(("--audit-jsonl", str(audit_path)))
    if profile_json_path is not None:
        command.extend(("--profile-json", str(profile_json_path)))
    return command


def _failure_class(
    timed_out: bool,
    exit_code: int,
    truncated_calls: tuple[ProfileCall, ...],
    unparseable: bool,
) -> str | None:
    """Name why an observation failed; a truncated call that still exits zero has not."""
    if not (timed_out or exit_code != 0):
        return None
    if timed_out:
        return "timeout"
    if truncated_calls:
        return "truncated_output"
    return "unparseable_output" if unparseable else "nonzero_exit"


def _redact_home(text: str) -> str:
    """Keep the operator's username out of published tracebacks."""
    home = str(Path.home())
    return text.replace(home, "~") if home != "/" else text


def run_review(
    repo: Path,
    config: RunConfig,
    executable: list[str],
    audit_path: Path | None = None,
    profile_json_path: Path | None = None,
) -> Observation:
    started = time.perf_counter()
    timed_out = False
    try:
        completed = subprocess.run(
            _command(config, executable, audit_path, profile_json_path),
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=config.timeout,
            check=False,
        )
        stdout, stderr, exit_code = completed.stdout, completed.stderr, completed.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode() if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        exit_code = 124
    wall = time.perf_counter() - started
    unparseable = False
    try:
        findings, legacy_profile, legacy_calls = (
            parse_review_output(stdout) if stdout.strip() else ((), "", ())
        )
    except ValueError:
        if exit_code == 0 and not timed_out:
            raise
        unparseable = True
        findings, legacy_profile, legacy_calls = (), "", ()
    profile, calls = legacy_profile, legacy_calls
    cost_usd = None
    if profile_json_path is not None:
        try:
            profile, calls, cost_usd = parse_profile_json(profile_json_path)
        except ValueError:
            if exit_code == 0 and not timed_out:
                raise
    if exit_code == 0 and not timed_out and not calls:
        raise ValueError("lgtmaybe review succeeded without usable profile call telemetry")
    calls = tuple(
        replace(call, truncated=True)
        if config.max_tokens is not None and call.output_tokens >= config.max_tokens
        else call
        for call in calls
    )
    truncated_calls = tuple(call for call in calls if call.truncated)
    truncated_seconds = sum(call.elapsed_seconds for call in truncated_calls)
    return Observation(
        findings=findings,
        stdout=stdout,
        stderr=_redact_home(stderr),
        profile=profile,
        calls=calls,
        wall_seconds=wall,
        wall_excluding_truncation_seconds=max(0.0, wall - truncated_seconds),
        exit_code=exit_code,
        timed_out=timed_out,
        failures=int(exit_code != 0 or timed_out),
        failure_class=_failure_class(timed_out, exit_code, truncated_calls, unparseable),
        truncation_lenses=tuple(call.label for call in truncated_calls),
        input_tokens=sum(call.input_tokens for call in calls),
        output_tokens=sum(call.output_tokens for call in calls),
        reasoning_tokens=sum(call.reasoning_tokens for call in calls),
        audit=read_audit_trace(audit_path),
        cost_usd=cost_usd,
    )


def reserve_raw_result_path(directory: Path, timestamp: str, slug: str) -> Path:
    """Claim the single unused path a configuration run writes to for its whole life."""
    directory.mkdir(parents=True, exist_ok=True)
    stamp = timestamp.replace(":", "").replace("-", "").replace("T", "-").replace("Z", "")
    path = directory / f"{stamp}-{slug}.json"
    suffix = 2
    while path.exists():
        path = directory / f"{stamp}-{slug}-{suffix}.json"
        suffix += 1
    return path


def write_raw_result(path: Path, data: dict[str, Any]) -> Path:
    """Replace a raw result atomically so an interrupted write cannot truncate evidence."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    temporary.replace(path)
    return path


def save_raw_result(directory: Path, timestamp: str, slug: str, data: dict[str, Any]) -> Path:
    return write_raw_result(reserve_raw_result_path(directory, timestamp, slug), data)


def _fully_rate_limited(observation: Observation) -> bool:
    """Whether lgtmaybe gave up because the provider rate-limited every review call."""
    return (
        observation.failures > 0
        and "every review call failed" in observation.stderr
        and "RateLimitError" in observation.stderr
    )


def _rate_limited_attempt(observation: Observation) -> dict[str, Any]:
    lines = [line for line in observation.stderr.splitlines() if line.strip()]
    return {
        "exit_code": observation.exit_code,
        "wall_seconds": observation.wall_seconds,
        "error": lines[-1] if lines else "",
    }


def _jsonable_observation(
    observation: Observation, observation_id: str, audit: dict[str, Any]
) -> dict[str, Any]:
    data = asdict(observation)
    data.pop("audit")
    data["observation_id"] = observation_id
    data["findings"] = [
        {**finding.raw, "finding_id": f"{observation_id}:finding:{index}"}
        for index, finding in enumerate(observation.findings, start=1)
    ]
    data["calls"] = [asdict(call) for call in observation.calls]
    data["audit"] = audit
    return data


def _review_option_supported(executable: list[str], option: str) -> bool:
    # lgtmaybe 3.1+ lists advanced options only under --help-all; older releases lack that flag.
    for help_flag in ("--help-all", "--help"):
        try:
            help_result = subprocess.run(
                [*executable, "review", help_flag],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if help_result.returncode == 0 and option in help_result.stdout:
            return True
    return False


def _has_feature_completeness_entry(cases: Sequence[CorpusCase]) -> bool:
    return any(
        entry.lens == FEATURE_COMPLETENESS
        for case in cases
        for entry in (*case.truth.expected, *case.truth.forbidden)
    )


def _audit_supported(executable: list[str]) -> bool:
    return _review_option_supported(executable, "--audit-jsonl")


def _profile_json_supported(executable: list[str]) -> bool:
    return _review_option_supported(executable, "--profile-json")


def _redact_api_base(value: str | None) -> str | None:
    if value is None:
        return None
    parts = urlsplit(value)
    host = parts.netloc.rsplit("@", 1)[-1]
    return urlunsplit((parts.scheme, host, parts.path, "<redacted>" if parts.query else "", ""))


def _parse_uv_tool_version(output: str) -> str | None:
    match = re.search(r"^lgtmaybe\s+v?([^\s,]+)", output, flags=re.MULTILINE)
    return f"lgtmaybe {match.group(1)}" if match else None


def _probe(command: list[str]) -> subprocess.CompletedProcess[str] | None:
    """Run a version probe; None when it hangs or cannot start."""
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _lgtmaybe_version(executable: list[str]) -> str:
    direct = _probe([*executable, "--version"])
    if direct and direct.returncode == 0 and direct.stdout.strip():
        return direct.stdout.strip()
    uv = shutil.which("uv")
    if uv:
        tools = _probe([uv, "tool", "list"])
        parsed = _parse_uv_tool_version(tools.stdout) if tools else None
        if parsed:
            return parsed
    return "unknown"


def execute_benchmark(root: Path, args: Any, executable: str | list[str]) -> Path:
    """Execute a full configuration run, persist it, and regenerate reports."""
    from lgtmaybe_bench.cli import resolved_concurrency
    from lgtmaybe_bench.corpus import (
        BREADTH_SHAPES,
        load_suite,
        select_cases,
        validate_breadth_matrix,
    )
    from lgtmaybe_bench.reporting import regenerate_reports

    suite = load_suite(root / "corpus", getattr(args, "suite", "legacy-v1"))
    if suite.id in BREADTH_SHAPES:
        validate_breadth_matrix(suite)
    cases = select_cases(list(suite.cases), args.case)
    profile = resolve_profile_args(args)
    executable_parts = [executable] if isinstance(executable, str) else executable
    version = _lgtmaybe_version(executable_parts)
    lens_supported = _review_option_supported(executable_parts, FEATURE_COMPLETENESS_OPTION)
    # The probe returns "lgtmaybe X.Y.Z"; name the release once in error messages.
    release = f"lgtmaybe {version.removeprefix('lgtmaybe ')}"
    if not lens_supported and _has_feature_completeness_entry(cases):
        raise ValueError(
            f"{suite.id} has feature-completeness cases but {release} does not list "
            f"{FEATURE_COMPLETENESS_OPTION}; upgrade lgtmaybe, or run the previous suite with "
            "--suite breadth-validated"
        )
    confidence_supported = _review_option_supported(executable_parts, MIN_CONFIDENCE_OPTION)
    broad_supported = _review_option_supported(executable_parts, DROP_BROAD_FINDINGS_OPTION)
    for supported, option, value, unfiltered in (
        (confidence_supported, MIN_CONFIDENCE_OPTION, profile.min_confidence, 0),
        (broad_supported, DROP_BROAD_FINDINGS_OPTION, profile.drop_broad_findings, False),
    ):
        if not supported and value != unfiltered:
            raise ValueError(
                f"{profile.id} asks for {option} but {release} does not list it; "
                "upgrade lgtmaybe, or drop the filter override"
            )
    config = RunConfig(
        provider=args.provider,
        model=args.model,
        reasoning_effort=profile.reasoning_effort,
        max_tokens=profile.max_tokens,
        max_input_tokens=profile.max_input_tokens,
        preset=profile.preset,
        api_base=args.api_base,
        concurrency=resolved_concurrency(args.provider, args.concurrency),
        timeout=args.timeout,
        reflect=profile.reflect,
        recursive=profile.recursive,
        spec_review=profile.spec_review,
        static_analysis=profile.static_analysis,
        mid_review_retrieval=profile.mid_review_retrieval,
        triage_model=profile.triage_model,
        feature_completeness=profile.feature_completeness if lens_supported else "unsupported",
        min_confidence=profile.min_confidence if confidence_supported else "unsupported",
        drop_broad_findings=profile.drop_broad_findings if broad_supported else "unsupported",
    )
    audit_supported = _audit_supported(executable_parts)
    profile_json_supported = _profile_json_supported(executable_parts)
    timestamp = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
    observations: list[dict[str, Any]] = []
    case_jobs = int(getattr(args, "case_jobs", 1) or 1)
    full_corpus = args.case is None and len(cases) == len(suite.cases)
    fail_fast = profile.id in FAIL_FAST_PROFILE_IDS and full_corpus

    def record(status: str, termination: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "schema_version": 2,
            "run_id": run_id,
            "status": status,
            "termination": termination,
            "timestamp": timestamp,
            "lgtmaybe_version": version,
            "configuration": {
                **asdict(config),
                "api_base": _redact_api_base(config.api_base),
                "suite": suite.id,
                "profile": profile.id,
                "base_profile": profile.base_profile_id,
                "profile_schema_version": profile.schema_version,
                "profile_canonical": profile.canonical,
                "diagnostic_overrides": list(profile.diagnostic_overrides),
                "resolved_profile": asdict(profile),
                "audit_available": audit_supported,
                "repeats": profile.repeats,
                "cases": [c.truth.name for c in cases],
                "full_corpus": full_corpus,
                "case_jobs": case_jobs,
            },
            "observations": observations,
        }

    slug = re.sub(r"[^a-z0-9]+", "-", f"{args.provider}-{args.model}".casefold()).strip("-")
    path = reserve_raw_result_path(root / "results" / "raw", timestamp, slug)
    run_id = path.stem
    schedule = [(repeat, case) for repeat in range(1, profile.repeats + 1) for case in cases]
    completed: dict[int, dict[str, Any]] = {}

    def attempt(case: CorpusCase) -> Observation:
        observed_version = _lgtmaybe_version(executable_parts)
        for delay in VERSION_PROBE_RETRY_DELAYS:
            if observed_version != "unknown" or version == "unknown":
                break
            time.sleep(delay)
            observed_version = _lgtmaybe_version(executable_parts)
        if observed_version != version:
            raise ValueError(
                f"lgtmaybe version changed during run: expected {version}, got {observed_version}"
            )
        with tempfile.TemporaryDirectory(prefix="lgtmaybe-bench-") as temporary:
            temporary_path = Path(temporary)
            repo = build_case_repo(case.path, temporary_path / "repo")
            audit_path = temporary_path / "audit.jsonl" if audit_supported else None
            profile_json_path = temporary_path / "profile.json" if profile_json_supported else None
            return run_review(
                repo,
                config,
                executable_parts,
                audit_path=audit_path,
                profile_json_path=profile_json_path,
            )

    def review(case: CorpusCase) -> tuple[Observation, list[dict[str, Any]]]:
        # A review the provider rate-limited throughout produced no model output, so it is
        # rerun after a wait rather than counted against the model.
        retries: list[dict[str, Any]] = []
        observation = attempt(case)
        for delay in RATE_LIMIT_RETRY_DELAYS:
            if not _fully_rate_limited(observation):
                break
            retries.append(_rate_limited_attempt(observation))
            time.sleep(delay)
            observation = attempt(case)
        return observation, retries

    def checkpoint(status: str, termination: dict[str, Any] | None = None) -> None:
        # Observations are written in schedule order, whatever order they finished in.
        observations[:] = [completed[index] for index in sorted(completed)]
        write_raw_result(path, record(status, termination))

    # Only this thread stores audits and writes the raw file; workers just review.
    with ThreadPoolExecutor(max_workers=case_jobs) as pool:
        pending: dict[Future[tuple[Observation, list[dict[str, Any]]]], int] = {}
        upcoming = iter(enumerate(schedule))

        def submit_next() -> None:
            for index, (_, case) in upcoming:
                pending[pool.submit(review, case)] = index
                return

        for _ in range(case_jobs):
            submit_next()
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in sorted(done, key=pending.__getitem__):
                index = pending.pop(future)
                repeat, case = schedule[index]
                observation, retries = future.result()
                observation_id = f"{run_id}:repeat:{repeat}:case:{case.truth.name}"
                completed[index] = {
                    "repeat": repeat,
                    "case": case.truth.name,
                    "ground_truth": case.raw,
                    **_jsonable_observation(
                        observation,
                        observation_id,
                        store_audit(root, observation_id, observation.audit),
                    ),
                    "rate_limit_retries": retries,
                }
                if fail_fast and observation.failures:
                    termination = {
                        "case": case.truth.name,
                        "classification": observation.failure_class,
                        "exit_code": observation.exit_code,
                        "observation_id": observation_id,
                        "repeat": repeat,
                        "timed_out": observation.timed_out,
                    }
                    # Reviews still running are not recorded: the run is already unscorable.
                    checkpoint(RAW_INELIGIBLE, termination)
                    pool.shutdown(wait=False, cancel_futures=True)
                    raise ValueError(
                        "canonical run stopped: "
                        f"{observation.failure_class} in repeat {repeat} case {case.truth.name} "
                        f"(exit {observation.exit_code}); recorded {RAW_INELIGIBLE} in {path.name}"
                    )
                checkpoint(RAW_IN_PROGRESS)
                submit_next()
    write_raw_result(path, record(RAW_COMPLETE))
    regenerate_reports(root)
    return path
