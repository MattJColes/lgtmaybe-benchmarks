from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from argparse import Namespace
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from lgtmaybe_bench import runner
from lgtmaybe_bench.adjudication import append_adjudication
from lgtmaybe_bench.audit import read_audit_trace
from lgtmaybe_bench.cli import build_parser, main, resolve_lgtmaybe_command, resolved_concurrency
from lgtmaybe_bench.profiles import (
    CANONICAL_PROFILE_ID,
    get_profile,
    resolve_profile,
    resolve_profile_args,
)
from lgtmaybe_bench.reporting import regenerate_reports
from lgtmaybe_bench.review_output import parse_review_output
from lgtmaybe_bench.runner import (
    RunConfig,
    _parse_uv_tool_version,
    build_case_repo,
    execute_benchmark,
    run_review,
    save_raw_result,
)
from lgtmaybe_bench.scoring import parse_case

PROFILE = """== lgtmaybe profile ==
total wall time: 9.0s

call             batch tries   elapsed   in_tok  out_tok think_tok cache_rd cache_wr  error
security             1     1     7.50s      100       20         5        0        0  output_limit
correctness          1     1     1.00s      110       10         0        0        0  -

tokens: 240 billable (210 in / 30 out) across 2 calls
"""

CURRENT_PROFILE = (
    "== lgtmaybe profile ==\n"
    "total wall time: 76.83s\n\n"
    "call             batch tries   elapsed   in_tok  out_tok think_tok  think_% "
    "cache_rd cache_wr  error\n"
    "security             1     1    76.83s    63923     8194      2034      25% "
    "       0        0  ProviderTruncated\n"
)

UNREPORTED_PROFILE = (
    "== lgtmaybe profile ==\n"
    "total wall time: 1807.50s\n\n"
    "call             batch tries   elapsed   in_tok  out_tok think_tok  think_% "
    "cache_rd cache_wr findings  error\n"
    "security             1     1     7.50s      100       20         -        - "
    "       0        0        2  -\n"
    "intent               1     1  1800.00s        0        0         -        - "
    "       0        0        -  ProviderTruncated: reasoning budget exhausted\n"
    "reasoning: 1,296 of 4,096 tokens spent across 2 calls over 1 batch retry\n"
)

RUNAWAY_PROFILE = (
    "== lgtmaybe profile ==\n"
    "total wall time: 3980.64s\n\n"
    "call             batch tries   elapsed   in_tok  out_tok think_tok  think_% "
    "cache_rd cache_wr findings  error\n"
    "security             1     1   900.00s    63923    16384      2034      25% "
    "       0        0        -  -\n"
    "correctness          1     1   900.00s    63923    16384      2034      25% "
    "       0        0        -  -\n"
    "performance          1     1   900.00s    63923    16384      2034      25% "
    "       0        0        -  -\n"
    "tests                1     1   900.00s    63923    16384      2034      25% "
    "       0        0        -  -\n"
)

STRUCTURED_PROFILE = {
    "schema_version": 1,
    "total_cost_usd": 0.12,
    "wall_seconds": 9.0,
    "total_tokens": 240,
    "returned_findings": 0,
    "stages": [],
    "calls": [
        {
            "label": "security",
            "batch": 1,
            "elapsed": 7.5,
            "attempts": 1,
            "input_tokens": 100,
            "output_tokens": 20,
            "cache_read_tokens": 0,
            "cache_creation_tokens": 0,
            "error": "output_limit",
            "reasoning_tokens": 5,
            "output_ceiling": 512,
            "findings": 0,
            "reasoning_share": 5 / 512,
        },
        {
            "label": "reflect",
            "batch": 0,
            "elapsed": 1.0,
            "attempts": 1,
            "input_tokens": 110,
            "output_tokens": 10,
            "cache_read_tokens": 0,
            "cache_creation_tokens": 0,
            "error": None,
            "reasoning_tokens": None,
            "output_ceiling": None,
            "findings": None,
            "reasoning_share": None,
        },
    ],
}


def test_removed_canonical_v1_profile_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown profile"):
        get_profile("canonical-v1")


def test_canonical_long_horizon_runs_the_full_preset_three_times_without_an_output_cap() -> None:
    profile = get_profile("canonical-long-horizon")

    assert profile.id == "canonical-long-horizon"
    assert profile.schema_version == 2
    assert profile.repeats == 3
    assert profile.preset == "full"
    assert profile.max_tokens is None
    assert profile.max_input_tokens == 100_000
    assert profile.reasoning_effort is None
    assert profile.reflect is True
    assert profile.recursive is True
    assert profile.spec_review is True
    assert profile.static_analysis is False
    assert profile.mid_review_retrieval is False


def test_canonical_profile_bounds_provider_output_and_keeps_three_repeats() -> None:
    profile = get_profile(CANONICAL_PROFILE_ID)

    assert profile.id == "canonical-breadth"
    assert profile.schema_version == 2
    assert profile.canonical is True
    assert profile.repeats == 3
    assert profile.preset == "fast"
    assert profile.max_tokens == 16_384
    assert profile.max_input_tokens == 100_000
    assert profile.reasoning_effort == "low"
    assert profile.reflect is True
    assert profile.recursive is True
    assert profile.spec_review is True
    assert profile.static_analysis is False
    assert profile.mid_review_retrieval is False


@pytest.mark.parametrize(
    ("profile_id", "field", "value"),
    [
        ("diagnostic-full-v1", "preset", "full"),
        ("diagnostic-4k-v1", "max_tokens", 4096),
        ("diagnostic-large-diff-v1", "max_input_tokens", 20_000),
    ],
)
def test_diagnostic_profiles_have_versioned_noncanonical_overrides(
    profile_id: str, field: str, value: object
) -> None:
    profile = get_profile(profile_id)

    assert profile.schema_version == 1
    assert profile.canonical is False
    assert profile.repeats == 1
    assert getattr(profile, field) == value


def test_override_of_canonical_profile_gets_diagnostic_identity() -> None:
    resolved = resolve_profile("canonical-long-horizon", {"max_tokens": 4096, "repeats": 1})

    assert resolved.id == "diagnostic-custom-v1"
    assert resolved.base_profile_id == "canonical-long-horizon"
    assert resolved.canonical is False
    assert resolved.max_tokens == 4096
    assert resolved.repeats == 1
    assert resolved.diagnostic_overrides == ("max_tokens", "repeats")


def test_override_of_canonical_breadth_gets_diagnostic_identity() -> None:
    resolved = resolve_profile("canonical-breadth", {"repeats": 1})

    assert resolved.id == "diagnostic-custom-v1"
    assert resolved.base_profile_id == "canonical-breadth"
    assert resolved.canonical is False
    assert resolved.max_tokens == 16_384
    assert resolved.repeats == 1
    assert resolved.diagnostic_overrides == ("repeats",)


def test_profiles_do_not_contain_language_specific_settings() -> None:
    for profile_id in (
        "canonical-long-horizon",
        "canonical-breadth",
        "diagnostic-full-v1",
        "diagnostic-4k-v1",
        "diagnostic-large-diff-v1",
    ):
        assert "language" not in get_profile(profile_id).__dataclass_fields__


def test_cli_defaults_and_repeatable_cases() -> None:
    args = build_parser().parse_args(
        ["run", "--provider", "ollama", "--model", "qwen", "--case", "a", "--case", "b"]
    )

    assert args.suite == "breadth-validated-v3"
    assert args.profile == "canonical-breadth"
    assert args.repeats is None
    assert args.preset is None
    assert args.timeout == 7200
    assert args.case == ["a", "b"]
    assert resolved_concurrency(args.provider, args.concurrency) == 1
    assert resolved_concurrency("openai-compatible", None) == 1
    assert resolved_concurrency("openai", None) == 6


def test_cli_accepts_named_suite_profile_and_focused_cases() -> None:
    args = build_parser().parse_args(
        [
            "run",
            "--provider",
            "ollama",
            "--model",
            "qwen",
            "--suite",
            "breadth",
            "--profile",
            "diagnostic-full-v1",
            "--case",
            "python-runtime-safety-v1",
        ]
    )

    assert args.suite == "breadth"
    assert args.profile == "diagnostic-full-v1"
    assert args.case == ["python-runtime-safety-v1"]
    assert resolve_profile_args(args).id == "diagnostic-full-v1"


def test_cli_override_changes_canonical_profile_to_diagnostic_identity() -> None:
    args = build_parser().parse_args(
        [
            "run",
            "--provider",
            "openai",
            "--model",
            "gpt",
            "--max-tokens",
            "4096",
            "--repeats",
            "1",
        ]
    )

    profile = resolve_profile_args(args)

    assert profile.id == "diagnostic-custom-v1"
    assert profile.canonical is False
    assert profile.diagnostic_overrides == ("max_tokens", "repeats")


def test_cli_review_options_are_recorded_as_diagnostic_overrides() -> None:
    args = build_parser().parse_args(
        [
            "run",
            "--provider",
            "ollama",
            "--model",
            "local",
            "--no-reflect",
            "--no-recursive",
            "--no-spec",
            "--static-analysis",
            "--mid-review-retrieval",
            "--triage-model",
            "local-triage",
        ]
    )
    profile = resolve_profile_args(args)

    assert profile.id == "diagnostic-custom-v1"
    assert profile.reflect is False
    assert profile.recursive is False
    assert profile.spec_review is False
    assert profile.static_analysis is True
    assert profile.mid_review_retrieval is True
    assert profile.triage_model == "local-triage"


def test_cli_budget_equal_to_canonical_breadth_keeps_canonical_identity() -> None:
    args = build_parser().parse_args(
        ["run", "--provider", "openai", "--model", "gpt", "--max-tokens", "16384"]
    )

    profile = resolve_profile_args(args)

    assert profile.id == "canonical-breadth"
    assert profile.canonical is True
    assert profile.diagnostic_overrides == ()


def test_cli_reasoning_effort_equal_to_canonical_breadth_keeps_canonical_identity() -> None:
    args = build_parser().parse_args(
        ["run", "--provider", "openai", "--model", "gpt", "--reasoning-effort", "low"]
    )

    profile = resolve_profile_args(args)

    assert profile.id == "canonical-breadth"
    assert profile.canonical is True
    assert profile.diagnostic_overrides == ()


def test_cli_other_reasoning_effort_still_gets_diagnostic_identity() -> None:
    args = build_parser().parse_args(
        ["run", "--provider", "openai", "--model", "gpt", "--reasoning-effort", "high"]
    )

    profile = resolve_profile_args(args)

    assert profile.id == "diagnostic-custom-v1"
    assert profile.canonical is False
    assert profile.diagnostic_overrides == ("reasoning_effort",)


def test_breadth_matrix_validation_runs_before_lgtmaybe(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)
    manifest = tmp_path / "corpus" / "suites" / "breadth.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["cases"].pop()
    manifest.write_text(json.dumps(data), encoding="utf-8")
    called = tmp_path / "lgtmaybe-called"
    fake.write_text(
        f"import pathlib\npathlib.Path({str(called)!r}).write_text('called')\nprint('not json')\n",
        encoding="utf-8",
    )
    args = _bench_args(
        suite="breadth",
        profile="canonical-breadth",
        case=None,
        repeats=None,
        preset=None,
        reasoning_effort=None,
        max_tokens=None,
        max_input_tokens=None,
    )

    with pytest.raises(ValueError, match="breadth requires 32 cases"):
        execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    assert not called.exists()


def test_uv_tool_version_parser() -> None:
    assert _parse_uv_tool_version("lgtmaybe v1.14.1\n- lgtmaybe\n") == "lgtmaybe 1.14.1"
    assert _parse_uv_tool_version("ruff v0.1\n") is None


def test_cli_rejects_missing_lgtmaybe() -> None:
    with pytest.raises(SystemExit) as error:
        main(["run", "--provider", "ollama", "--model", "fake", "--lgtmaybe", "missing-x"])

    assert error.value.code == 2


def test_cli_pins_the_bootstrapped_lgtmaybe_release(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        shutil, "which", lambda command: "C:/tools/uv.exe" if command == "uv" else None
    )
    calls: list[list[str]] = []
    latest_version = "1.15.0"

    def run(command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        package = next((part for part in command if part.startswith("lgtmaybe==")), None)
        version = package.removeprefix("lgtmaybe==") if package else latest_version
        return subprocess.CompletedProcess(command, 0, stdout=f"lgtmaybe {version}\n", stderr="")

    monkeypatch.setattr(subprocess, "run", run)

    command = resolve_lgtmaybe_command(None)
    latest_version = "1.16.0"
    resolved = subprocess.run([*command, "--version"], capture_output=True, text=True)

    assert calls == [
        [
            "C:/tools/uv.exe",
            "tool",
            "run",
            "--refresh-package",
            "lgtmaybe",
            "lgtmaybe@latest",
            "--version",
        ],
        [*command, "--version"],
    ]
    assert command == [
        "C:/tools/uv.exe",
        "tool",
        "run",
        "--from",
        "lgtmaybe==1.15.0",
        "lgtmaybe",
    ]
    assert resolved.stdout == "lgtmaybe 1.15.0\n"


def test_cli_fails_when_latest_lgtmaybe_cannot_be_bootstrapped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        shutil, "which", lambda command: "C:/tools/uv.exe" if command == "uv" else None
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(
            command, 1, stdout="", stderr="failed"
        ),
    )

    with pytest.raises(ValueError, match="latest lgtmaybe release"):
        resolve_lgtmaybe_command(None)


def test_parser_separates_json_and_profile() -> None:
    stdout = (
        json.dumps(
            [
                {
                    "file": "app.py",
                    "line": 4,
                    "severity": "high",
                    "title": "SQL injection",
                    "body": "parameterize the query",
                }
            ]
        )
        + "\n"
        + PROFILE
    )

    findings, profile, calls = parse_review_output(stdout)

    assert findings[0].title == "SQL injection"
    assert profile.startswith("== lgtmaybe profile ==")
    assert calls[0].label == "security"
    assert calls[0].elapsed_seconds == 7.5
    assert calls[0].reasoning_tokens == 5
    assert calls[0].findings is None
    assert calls[0].truncated is True


@pytest.mark.parametrize(
    ("header", "row", "expected_findings"),
    [
        (
            "call batch tries elapsed in_tok out_tok think_tok think_% cache_rd cache_wr error",
            "security 1 1 8.50s 5943 88 72 2% 0 4580 -",
            None,
        ),
        (
            "call batch tries elapsed in_tok out_tok think_tok think_% cache_rd cache_wr "
            "findings error",
            "security 1 1 8.50s 5943 88 72 2% 0 4580 0 -",
            0,
        ),
        (
            "call batch tries elapsed in_tok out_tok think_tok think_% cache_rd cache_wr "
            "findings error",
            "reflect 0 1 1.00s 100 15 0 - 0 0 - -",
            None,
        ),
    ],
)
def test_parser_accepts_additive_profile_columns(
    header: str, row: str, expected_findings: int | None
) -> None:
    _, _, calls = parse_review_output(f"[]\n== lgtmaybe profile ==\n{header}\n{row}\n")

    assert len(calls) == 1
    assert calls[0].findings == expected_findings


def test_parser_retains_every_final_finding_field() -> None:
    finding = {
        "path": "app.py",
        "line": 4,
        "side": "RIGHT",
        "severity": "high",
        "title": "Unsafe query",
        "body": "Use a bound value.",
        "failure_scenario": "An attacker changes the query.",
        "suggestion": "Bind the parameter.",
        "category": "security",
        "confidence": 9,
        "broad": False,
        "anchored": True,
        "anchor": "db.execute(query)",
        "future_schema_field": {"kept": True},
    }

    findings, _, _ = parse_review_output(json.dumps([finding]))

    assert findings[0].raw == finding


def test_checkpoint_and_final_raw_keep_stable_evidence_ids_and_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    snapshots: list[dict[str, Any]] = []
    write = runner.write_raw_result

    def capture(path: Path, data: dict[str, Any]) -> Path:
        snapshots.append(deepcopy(data))
        return write(path, data)

    monkeypatch.setattr(runner, "write_raw_result", capture)
    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])
    final = json.loads(raw_path.read_text(encoding="utf-8"))

    assert final["run_id"] == raw_path.stem
    assert final["configuration"]["resolved_profile"]["base_profile_id"] == "canonical-breadth"
    checkpoint_observation = snapshots[0]["observations"][0]
    final_observation = final["observations"][0]
    assert checkpoint_observation["observation_id"] == final_observation["observation_id"]
    assert (
        checkpoint_observation["findings"][0]["finding_id"]
        == final_observation["findings"][0]["finding_id"]
    )


def test_build_case_repo_produces_committed_diff(tmp_path: Path) -> None:
    case_dir = tmp_path / "case"
    (case_dir / "base").mkdir(parents=True)
    (case_dir / "changed").mkdir()
    (case_dir / "base" / "app.py").write_text("safe = True\n", encoding="utf-8")
    (case_dir / "changed" / "app.py").write_text("safe = False\n", encoding="utf-8")
    (case_dir / "case.json").write_text("{}", encoding="utf-8")

    repo = build_case_repo(case_dir, tmp_path / "repo")

    diff = subprocess.run(
        ["git", "diff", "--unified=0", "bench-base", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "-safe = True" in diff
    assert "+safe = False" in diff


def test_build_case_repo_detects_equal_size_change_with_preserved_timestamp(
    tmp_path: Path,
) -> None:
    case_dir = tmp_path / "case"
    (case_dir / "base").mkdir(parents=True)
    (case_dir / "changed").mkdir()
    base = case_dir / "base" / "README.md"
    changed = case_dir / "changed" / "README.md"
    base.write_text("timeout=30\n", encoding="utf-8")
    changed.write_text("timeout=10\n", encoding="utf-8")
    timestamp = 1_700_000_000
    os.utime(base, (timestamp, timestamp))
    os.utime(changed, (timestamp, timestamp))
    (case_dir / "case.json").write_text("{}", encoding="utf-8")

    repo = build_case_repo(case_dir, tmp_path / "repo")

    diff = subprocess.run(
        ["git", "diff", "--unified=0", "bench-base", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "-timeout=30" in diff
    assert "+timeout=10" in diff


def test_run_review_retains_failure_and_truncation(tmp_path: Path) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    executable.write_text(
        "import sys\n"
        'print(\'[{"file":"app.py","line":4,"severity":"high",\''
        '      \'"title":"SQL injection","body":"parameterize"}]\')\n'
        f"print({PROFILE!r})\n"
        "raise SystemExit(2)\n",
        encoding="utf-8",
    )
    repo = tmp_path / "repo"
    repo.mkdir()
    config = RunConfig(
        provider="ollama",
        model="fake",
        reasoning_effort=None,
        max_tokens=None,
        max_input_tokens=None,
        preset="full",
        api_base=None,
        concurrency=1,
        timeout=5,
    )

    observation = run_review(repo, config, ["python", str(executable)])

    assert observation.exit_code == 2
    assert observation.failures == 1
    assert observation.failure_class == "truncated_output"
    assert observation.truncation_lenses == ("security",)
    assert observation.input_tokens == 210
    assert observation.wall_excluding_truncation_seconds <= observation.wall_seconds
    assert observation.findings[0].title == "SQL injection"


def test_run_review_parses_current_profile_usage_and_truncation(tmp_path: Path) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    executable.write_text(f"print('[]')\nprint({CURRENT_PROFILE!r})\n", encoding="utf-8")
    config = RunConfig("openrouter", "fake", None, None, None, "full", None, 1, 5)

    observation = run_review(tmp_path, config, [sys.executable, str(executable)])

    assert observation.input_tokens == 63_923
    assert observation.output_tokens == 8_194
    assert observation.reasoning_tokens == 2_034
    assert observation.truncation_lenses == ("security",)
    assert observation.calls[0].error == "ProviderTruncated"


def test_run_review_redacts_home_directory_from_stored_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "operator"
    monkeypatch.setenv("HOME", str(home))
    executable = tmp_path / "fake-lgtmaybe.py"
    executable.write_text(
        f"import sys\nprint('[]')\nprint({CURRENT_PROFILE!r})\n"
        f"print('File \"{home}/.cache/uv/engine.py\", line 1', file=sys.stderr)\n",
        encoding="utf-8",
    )
    config = RunConfig("openrouter", "fake", None, None, None, "full", None, 1, 5)

    observation = run_review(tmp_path, config, [sys.executable, str(executable)])

    assert str(home) not in observation.stderr
    assert 'File "~/.cache/uv/engine.py", line 1' in observation.stderr


def test_run_review_parses_structured_profile_json_when_human_profile_is_on_stderr(
    tmp_path: Path,
) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    executable.write_text(
        "import json, pathlib, sys\n"
        "profile = pathlib.Path(sys.argv[sys.argv.index('--profile-json') + 1])\n"
        f"profile.write_text(json.dumps({STRUCTURED_PROFILE!r}), encoding='utf-8')\n"
        "print('[]')\n"
        f"print({PROFILE!r}, file=sys.stderr)\n",
        encoding="utf-8",
    )
    profile_path = tmp_path / "profile.json"
    config = RunConfig("openrouter", "fake", None, None, None, "full", None, 1, 5)

    observation = run_review(
        tmp_path,
        config,
        [sys.executable, str(executable)],
        profile_json_path=profile_path,
    )

    assert json.loads(observation.profile)["schema_version"] == 1
    assert [call.label for call in observation.calls] == ["security", "reflect"]
    assert observation.calls[0].findings == 0
    assert observation.calls[1].findings is None
    assert observation.calls[1].reasoning_tokens == 0
    assert observation.input_tokens == 210
    assert observation.output_tokens == 30
    assert observation.reasoning_tokens == 5
    assert observation.cost_usd == 0.12
    assert observation.truncation_lenses == ("security",)


@pytest.mark.parametrize(
    ("profile_source", "expected_error"),
    [
        (None, "profile JSON was not written"),
        ("{", "profile JSON was not valid JSON"),
        (json.dumps({**STRUCTURED_PROFILE, "schema_version": 2}), "profile schema version"),
        (json.dumps({**STRUCTURED_PROFILE, "calls": []}), "contained no calls"),
        (json.dumps({**STRUCTURED_PROFILE, "total_cost_usd": -1}), "total_cost_usd"),
        (json.dumps({**STRUCTURED_PROFILE, "total_cost_usd": float("nan")}), "total_cost_usd"),
    ],
)
def test_run_review_rejects_unusable_structured_profile_json(
    tmp_path: Path, profile_source: str | None, expected_error: str
) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    write_profile = (
        "profile = pathlib.Path(sys.argv[sys.argv.index('--profile-json') + 1])\n"
        f"profile.write_text({profile_source!r}, encoding='utf-8')\n"
        if profile_source is not None
        else ""
    )
    executable.write_text(
        "import pathlib, sys\n" + write_profile + "print('[]')\n",
        encoding="utf-8",
    )
    config = RunConfig("openrouter", "fake", None, None, None, "full", None, 1, 5)

    with pytest.raises(ValueError, match=expected_error):
        run_review(
            tmp_path,
            config,
            [sys.executable, str(executable)],
            profile_json_path=tmp_path / "profile.json",
        )


def test_run_review_retains_calls_whose_counts_were_never_reported(tmp_path: Path) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    executable.write_text(f"print('[]')\nprint({UNREPORTED_PROFILE!r})\n", encoding="utf-8")
    config = RunConfig("openai-compatible", "fake", None, None, None, "full", None, 1, 5)

    observation = run_review(tmp_path, config, [sys.executable, str(executable)])

    assert [call.label for call in observation.calls] == ["security", "intent"]
    assert observation.input_tokens == 100
    assert observation.output_tokens == 20
    assert observation.reasoning_tokens == 0
    assert observation.calls[0].findings == 2
    assert observation.calls[1].findings is None
    assert observation.calls[1].elapsed_seconds == 1800.0
    assert observation.calls[1].error == "ProviderTruncated: reasoning budget exhausted"
    assert observation.truncation_lenses == ("intent",)


def test_profile_summary_lines_are_never_parsed_as_calls() -> None:
    _, _, calls = parse_review_output("[]\n" + UNREPORTED_PROFILE)

    assert [call.label for call in calls] == ["security", "intent"]


def test_run_review_marks_a_call_at_the_output_ceiling_as_truncated(tmp_path: Path) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    profile = PROFILE.replace("20         5", "512         5").replace("output_limit", "-")
    executable.write_text(f"print('[]')\nprint({profile!r})\n", encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    config = RunConfig("ollama", "fake", None, 512, None, "full", None, 1, 5)

    observation = run_review(repo, config, [sys.executable, str(executable)])

    assert observation.truncation_lenses == ("security",)
    assert observation.calls[0].truncated is True


def test_canonical_v2_bounds_repeated_ceiling_generations(tmp_path: Path) -> None:
    executable = tmp_path / "fake-lgtmaybe.py"
    recorded = tmp_path / "argv.json"
    executable.write_text(
        "import json, pathlib, sys\n"
        f"pathlib.Path({str(recorded)!r}).write_text(json.dumps(sys.argv), encoding='utf-8')\n"
        "print('[]')\n"
        f"print({RUNAWAY_PROFILE!r})\n",
        encoding="utf-8",
    )
    repo = tmp_path / "repo"
    repo.mkdir()
    profile = get_profile(CANONICAL_PROFILE_ID)
    config = RunConfig(
        provider="openrouter",
        model="fake",
        reasoning_effort=profile.reasoning_effort,
        max_tokens=profile.max_tokens,
        max_input_tokens=profile.max_input_tokens,
        preset=profile.preset,
        api_base=None,
        concurrency=1,
        timeout=30,
    )

    observation = run_review(repo, config, [sys.executable, str(executable)])
    argv = json.loads(recorded.read_text(encoding="utf-8"))

    assert argv[argv.index("--max-tokens") + 1] == "16384"
    assert argv[argv.index("--reasoning-effort") + 1] == "low"
    assert len(observation.calls) == 4
    assert all(call.output_tokens == 16_384 and call.truncated for call in observation.calls)
    assert observation.truncation_lenses == ("security", "correctness", "performance", "tests")
    assert observation.wall_excluding_truncation_seconds == 0.0
    assert observation.failures == 0
    assert observation.failure_class is None
    assert observation.findings == ()


def test_malformed_output_fails_loudly() -> None:
    with pytest.raises(ValueError, match="valid JSON"):
        parse_review_output("not json")


def test_nonzero_command_retains_malformed_stdout(tmp_path: Path) -> None:
    executable = tmp_path / "failure.py"
    executable.write_text("print('provider failed')\nraise SystemExit(2)\n", encoding="utf-8")
    config = RunConfig("ollama", "fake", None, None, None, "full", None, 1, 5)

    observation = run_review(tmp_path, config, ["python", str(executable)])

    assert observation.exit_code == 2
    assert observation.stdout.strip() == "provider failed"
    assert observation.findings == ()
    assert observation.failure_class == "unparseable_output"


def test_nonzero_command_with_parseable_output_is_classified_by_its_exit(tmp_path: Path) -> None:
    executable = tmp_path / "failure.py"
    executable.write_text("print('[]')\nraise SystemExit(3)\n", encoding="utf-8")
    config = RunConfig("ollama", "fake", None, None, None, "full", None, 1, 5)

    observation = run_review(tmp_path, config, [sys.executable, str(executable)])

    assert observation.failures == 1
    assert observation.failure_class == "nonzero_exit"


def test_timeout_is_retained_as_failure(tmp_path: Path) -> None:
    executable = tmp_path / "slow.py"
    executable.write_text("import time\ntime.sleep(2)\n", encoding="utf-8")
    config = RunConfig("ollama", "fake", None, None, None, "full", None, 1, 1)

    observation = run_review(tmp_path, config, ["python", str(executable)])

    assert observation.timed_out is True
    assert observation.exit_code == 124
    assert observation.failures == 1
    assert observation.failure_class == "timeout"


def test_raw_result_is_atomic_and_does_not_add_secrets(tmp_path: Path) -> None:
    data = {"configuration": {"provider": "ollama"}, "observations": []}

    path = save_raw_result(tmp_path, "2026-08-13T00:00:00Z", "ollama-qwen", data)

    assert json.loads(path.read_text(encoding="utf-8")) == data
    assert not list(tmp_path.glob("*.tmp"))
    assert "api_key" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("status", "expected_state"),
    [("completed", "completed"), ("interrupted", "interrupted"), ("failed", "failed")],
)
def test_reads_terminal_audit_trace_states(
    tmp_path: Path, status: str, expected_state: str
) -> None:
    target = tmp_path / "audit.jsonl"
    target.write_text(
        json.dumps({"schema_version": 1, "event": "run_started"})
        + "\n"
        + json.dumps({"schema_version": 1, "event": "run_finished", "status": status})
        + "\n",
        encoding="utf-8",
    )

    capture = read_audit_trace(target)

    assert capture.state == expected_state
    assert capture.jsonl == target.read_text(encoding="utf-8")
    assert capture.schema_versions == (1,)


def test_reads_valid_partial_audit_prefix(tmp_path: Path) -> None:
    target = tmp_path / "audit.jsonl"
    partial = target.with_name(f"{target.name}.partial")
    partial.write_text(
        json.dumps({"schema_version": 1, "event": "call_started"}) + "\n",
        encoding="utf-8",
    )

    capture = read_audit_trace(target)

    assert capture.state == "partial"
    assert capture.jsonl == partial.read_text(encoding="utf-8")


def test_retains_malformed_and_unavailable_audit_outcomes(tmp_path: Path) -> None:
    target = tmp_path / "audit.jsonl"
    target.write_text('{"schema_version":1}\nnot-json\n', encoding="utf-8")

    malformed = read_audit_trace(target)
    target.unlink()
    unavailable = read_audit_trace(target)
    unsupported = read_audit_trace(None)

    assert malformed.state == "malformed"
    assert malformed.jsonl == '{"schema_version":1}\nnot-json\n'
    assert unavailable.state == "unavailable"
    assert unavailable.jsonl is None
    assert unsupported.state == "unsupported"
    assert unsupported.jsonl is None


def test_options_listed_only_under_help_all_are_still_used(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)
    fake.write_text(
        fake.read_text(encoding="utf-8").replace(
            "elif '--help' in sys.argv:\n",
            "elif '--help-all' in sys.argv:\n"
            "    print('--audit-jsonl FILE\\n--profile-json PATH')\n"
            "elif '--help' in sys.argv:\n"
            "    print('34 advanced tuning options: run `lgtmaybe review --help-all`')\n"
            "elif False:\n",
            1,
        ),
        encoding="utf-8",
    )

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])
    observation = json.loads(raw_path.read_text(encoding="utf-8"))["observations"][0]

    assert observation["calls"]
    assert observation["audit"]["state"] == "completed"


def test_compatible_cli_writes_one_hashed_gzip_audit_artifact_per_observation(
    tmp_path: Path,
) -> None:
    fake = _bench_workspace(tmp_path)
    fake.write_text(
        "import json, pathlib, sys\n"
        "if '--version' in sys.argv:\n"
        "    print('lgtmaybe 4.0.0+fake')\n"
        "elif '--help' in sys.argv:\n"
        "    print('--audit-jsonl FILE')\n"
        "else:\n"
        "    audit = pathlib.Path(sys.argv[sys.argv.index('--audit-jsonl') + 1])\n"
        "    events = [\n"
        "        {'schema_version': 1, 'event': 'run_started'},\n"
        "        {'schema_version': 1, 'event': 'candidate_parsed', 'candidate_id': 'c1'},\n"
        "        {'schema_version': 1, 'event': 'run_finished', 'status': 'completed'},\n"
        "    ]\n"
        "    audit.write_text(''.join(json.dumps(event) + '\\n' for event in events))\n"
        "    print(json.dumps([{'file':'app.py','line':2,'severity':'high',"
        "'title':'SQL injection','body':'parameterize interpolated SQL'}]))\n"
        f"    print({PROFILE!r})\n",
        encoding="utf-8",
    )

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    audit = raw["observations"][0]["audit"]
    artifact = tmp_path / audit["path"]

    assert audit["state"] == "completed"
    assert audit["schema_versions"] == [1]
    assert artifact.suffixes == [".jsonl", ".gz"]
    assert audit["sha256"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert '"event": "candidate_parsed"' in gzip.decompress(artifact.read_bytes()).decode()


def test_case_parser_accepts_multi_file_entry() -> None:
    case = parse_case(
        {
            "name": "multi",
            "changed_file": "app.py",
            "expected": [
                {"label": "bug", "lens": "spec", "file": "spec.md", "line": 1, "keywords": ["bug"]}
            ],
            "forbidden": [],
        }
    )

    assert case.expected[0].file == "spec.md"


def _bench_workspace(tmp_path: Path) -> Path:
    shutil.copytree("corpus", tmp_path / "corpus")
    (tmp_path / "README.md").write_text(
        "# Bench\n\n<!-- BENCH_RESULTS_START -->\nempty\n<!-- BENCH_RESULTS_END -->\n",
        encoding="utf-8",
    )
    fake = tmp_path / "fake_lgtmaybe.py"
    fake.write_text(
        "import json, pathlib, sys\n"
        "if '--version' in sys.argv:\n"
        "    print('lgtmaybe 4.0.0+fake')\n"
        "elif '--help' in sys.argv:\n"
        "    print('--audit-jsonl FILE\\n--profile-json PATH')\n"
        "else:\n"
        "    page_case = pathlib.Path('page.py').exists()\n"
        "    audit = pathlib.Path(sys.argv[sys.argv.index('--audit-jsonl') + 1])\n"
        "    profile = pathlib.Path(sys.argv[sys.argv.index('--profile-json') + 1])\n"
        f"    profile.write_text(json.dumps({STRUCTURED_PROFILE!r}), encoding='utf-8')\n"
        "    target = audit.with_name(audit.name + '.partial') if page_case else audit\n"
        "    status = 'interrupted' if page_case else 'completed'\n"
        "    events = [\n"
        "        {'schema_version': 1, 'event': 'run_started'},\n"
        "        {'schema_version': 1, 'event': 'candidate_parsed', 'candidate_id': 'c1'},\n"
        "        {'schema_version': 1, 'event': 'run_finished', 'status': status},\n"
        "    ]\n"
        "    target.write_text(''.join(json.dumps(event) + '\\n' for event in events))\n"
        "    finding = {\n"
        "        'path': 'page.py' if page_case else 'app.py', 'line': 2, 'side': 'RIGHT',\n"
        "        'severity': 'high', 'title': 'Off-by-one' if page_case else 'SQL injection',\n"
        "        'body': 'last item is skipped' if page_case else "
        "'parameterize interpolated SQL',\n"
        "        'failure_scenario': 'A valid item is omitted.' if page_case else "
        "'Input changes the query.',\n"
        "        'suggestion': 'Include the upper bound.' if page_case else "
        "'Bind the parameter.',\n"
        "        'category': 'correctness' if page_case else 'security', 'confidence': 9,\n"
        "        'broad': False, 'anchored': True, 'anchor': 'range' if page_case else 'execute',\n"
        "    }\n"
        "    print(json.dumps([finding]))\n"
        f"    print({PROFILE!r}, file=sys.stderr)\n",
        encoding="utf-8",
    )
    return fake


def _bench_args(**overrides: object) -> Namespace:
    defaults: dict[str, object] = {
        "provider": "ollama",
        "model": "fake",
        "reasoning_effort": "high",
        "max_tokens": 1000,
        "max_input_tokens": 2000,
        "preset": "full",
        "repeats": 1,
        "case": ["sql-injection-basic"],
        "api_base": "http://user:secret@localhost?key=secret",
        "concurrency": 1,
        "timeout": 30,
        "suite": "legacy-v1",
        "profile": "canonical-breadth",
    }
    return Namespace(**{**defaults, **overrides})


def test_fake_cli_runs_end_to_end_with_visible_truncation(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert raw["configuration"]["full_corpus"] is False
    assert raw["configuration"]["cases"] == ["sql-injection-basic"]
    assert raw["observations"][0]["truncation_lenses"] == ["security"]
    assert raw["observations"][0]["input_tokens"] == 210
    assert raw["observations"][0]["output_tokens"] == 30
    assert raw["observations"][0]["audit"]["state"] == "completed"
    assert raw["observations"][0]["findings"][0]["failure_scenario"]
    assert raw["status"] == "complete"
    assert "secret" not in raw_path.read_text(encoding="utf-8")
    detailed_results = (tmp_path / "RESULTS.md").read_text(encoding="utf-8")
    assert "## All stored runs" in detailed_results
    assert "fake" in detailed_results
    assert "No full benchmark runs recorded." in (tmp_path / "README.md").read_text(
        encoding="utf-8"
    )


def test_fake_cli_receives_diagnostic_review_settings(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)
    arguments = tmp_path / "review-args.json"
    source = fake.read_text(encoding="utf-8")
    source = source.replace(
        "else:\n    page_case =",
        f"else:\n    pathlib.Path({str(arguments)!r}).write_text(json.dumps(sys.argv))\n"
        "    page_case =",
    )
    fake.write_text(source, encoding="utf-8")

    raw_path = execute_benchmark(
        tmp_path,
        _bench_args(reflect=False, triage_model="local-triage"),
        [sys.executable, str(fake)],
    )
    command = json.loads(arguments.read_text(encoding="utf-8"))
    raw = json.loads(raw_path.read_text(encoding="utf-8"))

    assert "--no-reflect" in command
    assert command[command.index("--triage-model") + 1] == "local-triage"
    assert raw["configuration"]["profile"] == "diagnostic-custom-v1"
    assert raw["configuration"]["triage_model"] == "local-triage"
    assert raw["observations"][0]["cost_usd"] == 0.12
    assert "reflection off" in (tmp_path / "RESULTS.md").read_text(encoding="utf-8")


def test_fake_cli_retains_completed_and_interrupted_audit_artifacts(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page"])

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert [observation["audit"]["state"] for observation in raw["observations"]] == [
        "completed",
        "interrupted",
    ]
    for observation in raw["observations"]:
        artifact = tmp_path / observation["audit"]["path"]
        assert artifact.is_file()
        assert '"event": "run_finished"' in gzip.decompress(artifact.read_bytes()).decode()


def test_canonical_fake_cli_connects_evidence_scoring_and_reports(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)
    args = _bench_args(
        suite="breadth",
        profile="canonical-breadth",
        case=None,
        repeats=None,
        preset=None,
        reasoning_effort=None,
        max_tokens=None,
        max_input_tokens=None,
        api_base=None,
        concurrency=None,
        timeout=7200,
    )

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert raw["configuration"]["profile"] == "canonical-breadth"
    assert raw["configuration"]["profile_canonical"] is True
    assert raw["configuration"]["profile_schema_version"] == 2
    assert raw["configuration"]["reasoning_effort"] == "low"
    assert raw["configuration"]["resolved_profile"]["reasoning_effort"] == "low"
    assert raw["configuration"]["full_corpus"] is True
    assert len(raw["observations"]) == 32 * 3
    observation = raw["observations"][0]
    finding = observation["findings"][0]
    append_adjudication(
        tmp_path / "results" / "adjudications" / "acceptance.jsonl",
        {
            "event_id": "acceptance-adjudication-1",
            "suite": "breadth",
            "run_id": raw["run_id"],
            "observation_id": observation["observation_id"],
            "repeat": observation["repeat"],
            "evidence_kind": "finding",
            "evidence_id": finding["finding_id"],
            "classification": "false_positive",
            "reason": "acceptance fixture intentionally emits an unrelated finding",
            "adjudicator": "benchmark-test",
            "timestamp": "2026-08-14T00:00:00Z",
            "supersedes": None,
        },
    )
    regenerate_reports(tmp_path)

    dashboard_data = json.loads((tmp_path / "dashboard" / "data.json").read_text())
    dashboard_run = next(run for run in dashboard_data["runs"] if run["run_id"] == raw["run_id"])
    audit_path = observation["audit"]["path"]
    assert dashboard_run["canonical"] is False
    assert dashboard_run["metrics"]["adjudication_coverage"] > 0
    assert audit_path in dashboard_run["audit_paths"]
    assert raw_path.relative_to(tmp_path).as_posix() in (tmp_path / "RESULTS.md").read_text()
    assert audit_path in (tmp_path / "RESULTS.md").read_text()
    assert "fake" in (tmp_path / "README.md").read_text()
    assert "RESULTS.md" in (tmp_path / "dashboard" / "index.html").read_text()


def test_invalid_breadth_matrix_fails_before_invoking_lgtmaybe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    manifest = tmp_path / "corpus" / "suites" / "breadth.json"
    suite = json.loads(manifest.read_text(encoding="utf-8"))
    suite["cases"].pop()
    manifest.write_text(json.dumps(suite), encoding="utf-8")
    monkeypatch.setattr(
        runner,
        "_lgtmaybe_version",
        lambda _: pytest.fail("lgtmaybe was invoked before breadth validation"),
    )

    with pytest.raises(ValueError, match="breadth requires 32 cases"):
        execute_benchmark(
            tmp_path,
            _bench_args(suite="breadth", case=None),
            [sys.executable, str(fake)],
        )


def test_late_case_failure_retains_completed_observations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    original = runner.build_case_repo
    calls = {"count": 0}

    def failing_build(case_dir: Path, destination: Path) -> Path:
        calls["count"] += 1
        if calls["count"] == 2:
            raise subprocess.CalledProcessError(1, ["git", "commit"])
        return original(case_dir, destination)

    monkeypatch.setattr(runner, "build_case_repo", failing_build)
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page", "deep-nesting"])

    with pytest.raises(subprocess.CalledProcessError):
        execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw_files = list((tmp_path / "results" / "raw").glob("*.json"))
    assert len(raw_files) == 1
    raw = json.loads(raw_files[0].read_text(encoding="utf-8"))
    assert raw["status"] == "in_progress"
    assert [observation["case"] for observation in raw["observations"]] == ["sql-injection-basic"]
    assert "secret" not in raw_files[0].read_text(encoding="utf-8")
    assert not list((tmp_path / "results" / "raw").glob("*.tmp"))


def test_transient_unknown_version_probe_is_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    versions = iter(("lgtmaybe fake-1.0", "lgtmaybe fake-1.0", "unknown", "lgtmaybe fake-1.0"))
    monkeypatch.setattr(runner, "_lgtmaybe_version", lambda _: next(versions))
    monkeypatch.setattr(runner, "VERSION_PROBE_RETRY_DELAYS", (0, 0))
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page"])

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    assert json.loads(raw_path.read_text(encoding="utf-8"))["status"] == "complete"


def test_persistently_unknown_version_probe_stops_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    versions = iter(("lgtmaybe fake-1.0", "lgtmaybe fake-1.0"))
    monkeypatch.setattr(runner, "_lgtmaybe_version", lambda _: next(versions, "unknown"))
    monkeypatch.setattr(runner, "VERSION_PROBE_RETRY_DELAYS", (0, 0))
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page"])

    with pytest.raises(ValueError, match="expected lgtmaybe fake-1.0, got unknown"):
        execute_benchmark(tmp_path, args, [sys.executable, str(fake)])


def test_version_unknown_from_the_start_is_not_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    monkeypatch.setattr(runner, "_lgtmaybe_version", lambda _: "unknown")
    # Patch only the runner's clock: test workers have threads of their own that sleep.
    runner_clock = SimpleNamespace(
        perf_counter=time.perf_counter, sleep=lambda _: pytest.fail("probe was retried")
    )
    monkeypatch.setattr(runner, "time", runner_clock)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    assert json.loads(raw_path.read_text(encoding="utf-8"))["status"] == "complete"


def test_version_probe_that_times_out_reports_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    def hung(command: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", hung)

    assert runner._lgtmaybe_version(["lgtmaybe"]) == "unknown"


def test_late_version_mismatch_retains_completed_observations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = _bench_workspace(tmp_path)
    versions = iter(("lgtmaybe fake-1.0", "lgtmaybe fake-1.0", "lgtmaybe fake-2.0"))
    monkeypatch.setattr(runner, "_lgtmaybe_version", lambda _: next(versions))
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page"])

    with pytest.raises(ValueError, match="lgtmaybe version changed during run"):
        execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw_files = list((tmp_path / "results" / "raw").glob("*.json"))
    assert len(raw_files) == 1
    raw = json.loads(raw_files[0].read_text(encoding="utf-8"))
    assert raw["lgtmaybe_version"] == "lgtmaybe fake-1.0"
    assert raw["status"] == "in_progress"
    assert [observation["case"] for observation in raw["observations"]] == ["sql-injection-basic"]


def test_checkpoints_reuse_one_reserved_file(tmp_path: Path) -> None:
    fake = _bench_workspace(tmp_path)
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page"], repeats=2)

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    assert list((tmp_path / "results" / "raw").glob("*.json")) == [raw_path]
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert len(raw["observations"]) == 4
    assert raw["status"] == "complete"


ALWAYS_FAILS = "    print('provider failed')\n    sys.exit(1)\n"
FIRST_REVIEW_FAILS = (
    "    if log.read_text(encoding='utf-8').count('review') == 1:\n"
    "        print('provider failed')\n"
    "        sys.exit(1)\n"
    "    print(json.dumps([]))\n"
    f"    print({PROFILE!r})\n"
)


def _failing_fake(tmp_path: Path, review_body: str) -> Path:
    """Write a fake lgtmaybe that logs each review invocation so stopping is observable."""
    fake = tmp_path / "failing_lgtmaybe.py"
    fake.write_text(
        "import json, pathlib, sys\n"
        "if '--version' in sys.argv:\n"
        "    print('lgtmaybe 4.0.0+fake')\n"
        "elif '--help-all' in sys.argv:\n"
        "    sys.exit(2)\n"
        "elif '--help' in sys.argv:\n"
        "    print('--audit-jsonl FILE')\n"
        "else:\n"
        "    log = pathlib.Path(sys.argv[0]).with_name('invocations.log')\n"
        "    with log.open('a', encoding='utf-8') as stream:\n"
        "        stream.write('review\\n')\n" + review_body,
        encoding="utf-8",
    )
    return fake


def _full_corpus_args(suite: str, profile: str) -> Namespace:
    return _bench_args(
        suite=suite,
        profile=profile,
        case=None,
        repeats=None,
        preset=None,
        reasoning_effort=None,
        max_tokens=None,
        max_input_tokens=None,
        api_base=None,
        concurrency=None,
        timeout=7200,
    )


def _reviews(tmp_path: Path) -> int:
    log = tmp_path / "invocations.log"
    return log.read_text(encoding="utf-8").count("review") if log.exists() else 0


def _abandoned_run(tmp_path: Path, suite: str, profile: str) -> dict[str, Any]:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, ALWAYS_FAILS)

    with pytest.raises(ValueError, match="canonical run stopped"):
        execute_benchmark(tmp_path, _full_corpus_args(suite, profile), [sys.executable, str(fake)])

    raw_files = list((tmp_path / "results" / "raw").glob("*.json"))
    assert len(raw_files) == 1
    stored: dict[str, Any] = json.loads(raw_files[0].read_text(encoding="utf-8"))
    return stored


def test_canonical_breadth_run_stops_at_its_first_failed_observation(tmp_path: Path) -> None:
    raw = _abandoned_run(tmp_path, "breadth", "canonical-breadth")

    assert _reviews(tmp_path) == 1
    assert raw["status"] == "ineligible"
    assert len(raw["observations"]) == 1
    assert raw["observations"][0]["failures"] == 1
    assert not list((tmp_path / "results" / "raw").glob("*.tmp"))


def test_canonical_long_horizon_run_stops_at_its_first_failed_observation(tmp_path: Path) -> None:
    raw = _abandoned_run(tmp_path, "long-horizon", "canonical-long-horizon")

    assert _reviews(tmp_path) == 1
    assert raw["status"] == "ineligible"
    assert len(raw["observations"]) == 1


def test_ineligible_record_names_the_observation_that_stopped_the_run(tmp_path: Path) -> None:
    raw = _abandoned_run(tmp_path, "breadth", "canonical-breadth")

    observation = raw["observations"][0]
    assert raw["termination"] == {
        "case": observation["case"],
        "classification": "unparseable_output",
        "exit_code": 1,
        "observation_id": observation["observation_id"],
        "repeat": 1,
        "timed_out": False,
    }
    assert observation["failure_class"] == "unparseable_output"


def test_focused_run_keeps_collecting_failures(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, FIRST_REVIEW_FAILS)
    args = _bench_args(case=["sql-injection-basic", "off-by-one-page", "deep-nesting"])

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert _reviews(tmp_path) == 3
    assert raw["status"] == "complete"
    assert raw["termination"] is None
    assert [observation["failures"] for observation in raw["observations"]] == [1, 0, 0]


def test_diagnostic_full_corpus_run_keeps_collecting_failures(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, FIRST_REVIEW_FAILS)
    args = _full_corpus_args("long-horizon", "diagnostic-full-v1")

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert _reviews(tmp_path) == 5
    assert raw["configuration"]["full_corpus"] is True
    assert raw["status"] == "complete"
    assert [observation["failures"] for observation in raw["observations"]] == [1, 0, 0, 0, 0]


def test_full_fake_cli_run_records_full_corpus_scope(tmp_path: Path) -> None:
    shutil.copytree("corpus", tmp_path / "corpus")
    (tmp_path / "README.md").write_text(
        "# Bench\n\n<!-- BENCH_RESULTS_START -->\nempty\n<!-- BENCH_RESULTS_END -->\n",
        encoding="utf-8",
    )
    fake = tmp_path / "fake_lgtmaybe.py"
    fake.write_text(
        "import sys\n"
        "if '--version' in sys.argv:\n"
        "    print('lgtmaybe 4.0.0+fake')\n"
        "else:\n"
        "    print('[]')\n"
        f"    print({PROFILE!r})\n",
        encoding="utf-8",
    )
    args = Namespace(
        provider="ollama",
        model="fake",
        reasoning_effort=None,
        max_tokens=None,
        max_input_tokens=None,
        preset="full",
        repeats=1,
        case=None,
        api_base=None,
        concurrency=None,
        timeout=7200,
    )

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert raw["configuration"]["full_corpus"] is True
    assert len(raw["configuration"]["cases"]) == 20
    assert "## Per-lens recall" in (tmp_path / "RESULTS.md").read_text(encoding="utf-8")


def test_runner_validates_the_v2_matrix_before_any_review(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, ALWAYS_FAILS)
    manifest = tmp_path / "corpus" / "suites" / "breadth-validated-v2.json"
    raw = json.loads(manifest.read_text(encoding="utf-8"))
    raw["cases"] = raw["cases"][:-1]
    manifest.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ValueError, match="breadth requires 53 cases"):
        execute_benchmark(
            tmp_path,
            _full_corpus_args("breadth-validated-v2", "canonical-breadth"),
            [sys.executable, str(fake)],
        )

    assert _reviews(tmp_path) == 0
    assert not list((tmp_path / "results" / "raw").glob("*.json"))


def test_canonical_profile_keeps_the_feature_completeness_lens_on() -> None:
    assert get_profile(CANONICAL_PROFILE_ID).feature_completeness is True


def test_turning_feature_completeness_off_is_a_diagnostic_override() -> None:
    args = build_parser().parse_args(
        ["run", "--provider", "ollama", "--model", "local", "--no-feature-completeness"]
    )
    profile = resolve_profile_args(args)

    assert profile.id == "diagnostic-custom-v1"
    assert profile.feature_completeness is False
    assert profile.diagnostic_overrides == ("feature_completeness",)


def _switch_fake(tmp_path: Path, *, supports_lens: bool, options: tuple[str, ...] = ()) -> Path:
    """A fake lgtmaybe that logs each review's argv and lists the options it supports."""
    _bench_workspace(tmp_path)
    listed = (
        "--audit-jsonl FILE",
        *(("--feature-completeness",) if supports_lens else ()),
        *options,
    )
    help_text = "\\n".join(listed)
    fake = tmp_path / "switch_lgtmaybe.py"
    fake.write_text(
        "import json, pathlib, sys\n"
        "if '--version' in sys.argv:\n"
        "    print('lgtmaybe 4.0.0+fake')\n"
        "elif '--help-all' in sys.argv:\n"
        "    sys.exit(2)\n"
        "elif '--help' in sys.argv:\n"
        f"    print('{help_text}')\n"
        "else:\n"
        "    log = pathlib.Path(sys.argv[0]).with_name('invocations.log')\n"
        "    with log.open('a', encoding='utf-8') as stream:\n"
        "        stream.write('review ' + json.dumps(sys.argv[1:]) + '\\n')\n"
        "    print(json.dumps([]))\n"
        f"    print({PROFILE!r})\n",
        encoding="utf-8",
    )
    return fake


def _review_argv(tmp_path: Path) -> list[str]:
    line = (tmp_path / "invocations.log").read_text(encoding="utf-8").splitlines()[0]
    argv: list[str] = json.loads(line.removeprefix("review "))
    return argv


def test_release_with_the_lens_gets_the_switch_and_records_it(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True)
    args = _bench_args(suite="breadth-validated-v2", case=["python-feature-completeness-gap-v1"])

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    assert "--feature-completeness" in _review_argv(tmp_path)
    configuration = json.loads(raw_path.read_text(encoding="utf-8"))["configuration"]
    assert configuration["feature_completeness"] is True


def test_turned_off_lens_passes_the_negative_switch(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True)
    args = _bench_args(feature_completeness=False)

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    assert "--no-feature-completeness" in _review_argv(tmp_path)
    configuration = json.loads(raw_path.read_text(encoding="utf-8"))["configuration"]
    assert configuration["feature_completeness"] is False
    assert "feature_completeness" in configuration["diagnostic_overrides"]


def test_older_release_omits_the_switch_and_records_unsupported(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=False)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    assert not any("feature-completeness" in part for part in _review_argv(tmp_path))
    configuration = json.loads(raw_path.read_text(encoding="utf-8"))["configuration"]
    assert configuration["feature_completeness"] == "unsupported"


@pytest.mark.parametrize("case", [["python-feature-completeness-gap-v1"], None])
def test_feature_completeness_cases_need_a_release_with_the_lens(
    tmp_path: Path, case: list[str] | None
) -> None:
    fake = _switch_fake(tmp_path, supports_lens=False)
    args = _full_corpus_args("breadth-validated-v2", "canonical-breadth")
    args.case = case

    with pytest.raises(ValueError) as failure:
        execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    message = str(failure.value)
    assert "lgtmaybe 4.0.0+fake does not list" in message
    assert "lgtmaybe lgtmaybe" not in message
    assert "--feature-completeness" in message
    assert "--suite breadth-validated" in message
    assert _reviews(tmp_path) == 0
    assert not (tmp_path / "results" / "raw").exists() or not list(
        (tmp_path / "results" / "raw").iterdir()
    )


FILTER_OPTIONS = ("--min-confidence INTEGER", "--drop-broad-findings / --keep-broad-findings")


@pytest.mark.parametrize("profile_id", [CANONICAL_PROFILE_ID, "canonical-long-horizon"])
def test_canonical_profiles_measure_every_lens_unfiltered(profile_id: str) -> None:
    profile = get_profile(profile_id)

    assert profile.min_confidence == 0
    assert profile.drop_broad_findings is False


def test_turning_the_review_filters_on_is_a_diagnostic_override() -> None:
    args = build_parser().parse_args(
        [
            "run",
            "--provider",
            "ollama",
            "--model",
            "local",
            "--min-confidence",
            "5",
            "--drop-broad-findings",
        ]
    )
    profile = resolve_profile_args(args)

    assert profile.id == "diagnostic-custom-v1"
    assert profile.min_confidence == 5
    assert profile.drop_broad_findings is True
    assert profile.diagnostic_overrides == ("drop_broad_findings", "min_confidence")


def test_release_with_the_filters_gets_them_pinned_off(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True, options=FILTER_OPTIONS)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    argv = _review_argv(tmp_path)
    assert argv[argv.index("--min-confidence") + 1] == "0"
    assert "--keep-broad-findings" in argv
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert raw["configuration"]["min_confidence"] == 0
    assert raw["configuration"]["drop_broad_findings"] is False
    assert "min_confidence" not in raw["configuration"]["diagnostic_overrides"]
    assert "drop_broad_findings" not in raw["configuration"]["diagnostic_overrides"]


def test_turned_on_filters_pass_their_values(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True, options=FILTER_OPTIONS)
    args = _bench_args(min_confidence=5, drop_broad_findings=True)

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    argv = _review_argv(tmp_path)
    assert argv[argv.index("--min-confidence") + 1] == "5"
    assert "--drop-broad-findings" in argv
    configuration = json.loads(raw_path.read_text(encoding="utf-8"))["configuration"]
    assert configuration["min_confidence"] == 5
    assert configuration["drop_broad_findings"] is True


def test_older_release_omits_the_filters_and_records_unsupported(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True, options=("--min-confidence INTEGER",))

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    argv = _review_argv(tmp_path)
    assert argv[argv.index("--min-confidence") + 1] == "0"
    assert not any("broad-findings" in part for part in argv)
    configuration = json.loads(raw_path.read_text(encoding="utf-8"))["configuration"]
    assert configuration["min_confidence"] == 0
    assert configuration["drop_broad_findings"] == "unsupported"


def test_release_without_either_filter_records_both_unsupported(tmp_path: Path) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    argv = _review_argv(tmp_path)
    assert "--min-confidence" not in argv
    assert not any("broad-findings" in part for part in argv)
    configuration = json.loads(raw_path.read_text(encoding="utf-8"))["configuration"]
    assert configuration["min_confidence"] == "unsupported"
    assert configuration["drop_broad_findings"] == "unsupported"


@pytest.mark.parametrize(
    ("override", "option"),
    [
        ({"min_confidence": 5}, "--min-confidence"),
        ({"drop_broad_findings": True}, "--drop-broad-findings"),
    ],
)
def test_a_filter_the_release_cannot_apply_fails_before_any_review(
    tmp_path: Path, override: dict[str, object], option: str
) -> None:
    fake = _switch_fake(tmp_path, supports_lens=True)

    with pytest.raises(ValueError) as failure:
        execute_benchmark(tmp_path, _bench_args(**override), [sys.executable, str(fake)])

    message = str(failure.value)
    assert "lgtmaybe 4.0.0+fake does not list" in message
    assert "lgtmaybe lgtmaybe" not in message
    assert option in message
    assert _reviews(tmp_path) == 0
    assert not (tmp_path / "results" / "raw").exists() or not list(
        (tmp_path / "results" / "raw").iterdir()
    )


# A review that logs when it starts and ends, so overlap between observations is observable.
# The SQL-injection case sleeps longest, so later cases finish before it does.
TIMED_REVIEW = (
    "    import time\n"
    "    slow = pathlib.Path('app.py').exists() and not pathlib.Path('page.py').exists()\n"
    "    with log.open('a', encoding='utf-8') as stream:\n"
    "        stream.write('start\\n')\n"
    "    time.sleep(0.8 if slow else 0.2)\n"
    "    with log.open('a', encoding='utf-8') as stream:\n"
    "        stream.write('end\\n')\n"
    "    print(json.dumps([]))\n"
    f"    print({PROFILE!r})\n"
)

PARALLEL_CASES = ["sql-injection-basic", "off-by-one-page", "deep-nesting"]


def _most_overlapping(tmp_path: Path) -> int:
    running = most = 0
    for line in (tmp_path / "invocations.log").read_text(encoding="utf-8").split():
        if line == "start":
            running += 1
            most = max(most, running)
        elif line == "end":
            running -= 1
    return most


def test_case_jobs_review_observations_concurrently_in_schedule_order(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, TIMED_REVIEW)
    args = _bench_args(case=PARALLEL_CASES, case_jobs=3)

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert _most_overlapping(tmp_path) > 1
    assert raw["status"] == "complete"
    assert raw["configuration"]["case_jobs"] == 3
    assert [observation["case"] for observation in raw["observations"]] == PARALLEL_CASES


def test_runs_without_case_jobs_stay_sequential(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, TIMED_REVIEW)
    args = _bench_args(case=PARALLEL_CASES)

    raw_path = execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert _most_overlapping(tmp_path) == 1
    assert raw["configuration"]["case_jobs"] == 1
    assert [observation["case"] for observation in raw["observations"]] == PARALLEL_CASES


def test_parallel_canonical_run_stops_at_its_first_failed_observation(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, ALWAYS_FAILS)
    args = _full_corpus_args("long-horizon", "canonical-long-horizon")
    args.case_jobs = 2

    with pytest.raises(ValueError, match="canonical run stopped"):
        execute_benchmark(tmp_path, args, [sys.executable, str(fake)])

    raw_files = list((tmp_path / "results" / "raw").glob("*.json"))
    raw = json.loads(raw_files[0].read_text(encoding="utf-8"))
    assert _reviews(tmp_path) <= 2
    assert raw["status"] == "ineligible"
    assert raw["configuration"]["profile"] == "canonical-long-horizon"
    assert len(raw["observations"]) == 1
    assert raw["termination"]["observation_id"] == raw["observations"][0]["observation_id"]


def test_case_jobs_must_be_positive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit):
        main(["run", "--provider", "ollama", "--model", "fake", "--case-jobs", "0"])

    assert "--case-jobs must be at least 1" in capsys.readouterr().err


RATE_LIMITED = (
    "    sys.stderr.write('Error: review incomplete: every review call failed (RateLimitError: "
    "litellm.RateLimitError: qwen/qwen3.8-flash is temporarily rate-limited upstream)\\n')\n"
    "    sys.exit(1)\n"
)
FIRST_REVIEW_RATE_LIMITED = (
    "    if log.read_text(encoding='utf-8').count('review') == 1:\n"
    + RATE_LIMITED.replace("    ", "        ", 2)
    + "    print(json.dumps([]))\n"
    f"    print({PROFILE!r})\n"
)
PARTLY_RATE_LIMITED = (
    "    sys.stderr.write('RateLimitError on security; review incomplete\\n')\n    sys.exit(1)\n"
)


@pytest.fixture
def no_retry_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "RATE_LIMIT_RETRY_DELAYS", (0, 0, 0))


@pytest.mark.usefixtures("no_retry_wait")
def test_a_fully_rate_limited_review_is_retried(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, FIRST_REVIEW_RATE_LIMITED)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    observation = raw["observations"][0]
    assert _reviews(tmp_path) == 2
    assert raw["status"] == "complete"
    assert observation["failures"] == 0
    assert len(observation["rate_limit_retries"]) == 1
    retry = observation["rate_limit_retries"][0]
    assert retry["exit_code"] == 1
    assert "RateLimitError" in retry["error"]


@pytest.mark.usefixtures("no_retry_wait")
def test_a_canonical_run_stops_when_rate_limit_retries_run_out(tmp_path: Path) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, RATE_LIMITED)

    with pytest.raises(ValueError, match="canonical run stopped"):
        execute_benchmark(
            tmp_path,
            _full_corpus_args("long-horizon", "canonical-long-horizon"),
            [sys.executable, str(fake)],
        )

    raw = json.loads(next((tmp_path / "results" / "raw").glob("*.json")).read_text("utf-8"))
    assert _reviews(tmp_path) == 4
    assert raw["status"] == "ineligible"
    assert len(raw["observations"][0]["rate_limit_retries"]) == 3


@pytest.mark.usefixtures("no_retry_wait")
@pytest.mark.parametrize("body", [ALWAYS_FAILS, PARTLY_RATE_LIMITED])
def test_other_failures_are_not_retried(tmp_path: Path, body: str) -> None:
    _bench_workspace(tmp_path)
    fake = _failing_fake(tmp_path, body)

    raw_path = execute_benchmark(tmp_path, _bench_args(), [sys.executable, str(fake)])

    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    assert _reviews(tmp_path) == 1
    assert raw["observations"][0]["failures"] == 1
    assert raw["observations"][0]["rate_limit_retries"] == []
