"""Command-line interface for benchmark execution and report regeneration."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

LOCAL_PROVIDERS = {"ollama", "openai-compatible"}


def resolved_concurrency(provider: str, requested: int | None) -> int:
    return requested if requested is not None else (1 if provider in LOCAL_PROVIDERS else 6)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bench", description="Benchmark lgtmaybe configurations")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run = subparsers.add_parser("run", help="run lgtmaybe against the benchmark corpus")
    run.add_argument("--provider", required=True)
    run.add_argument("--model", required=True)
    run.add_argument("--suite", default="breadth-validated-v3.1")
    run.add_argument("--profile", default="canonical-breadth")
    run.add_argument("--reasoning-effort")
    run.add_argument("--max-tokens", type=int)
    run.add_argument("--max-input-tokens", type=int)
    run.add_argument("--preset", choices=("fast", "full"))
    for option in (
        "reflect",
        "recursive",
        "spec",
        "static-analysis",
        "mid-review-retrieval",
        "feature-completeness",
    ):
        destination = "spec_review" if option == "spec" else option.replace("-", "_")
        run.add_argument(f"--{option}", dest=destination, action="store_true", default=None)
        run.add_argument(f"--no-{option}", dest=destination, action="store_false")
    run.add_argument("--min-confidence", type=int, choices=range(11), metavar="0-10")
    run.add_argument(
        "--drop-broad-findings", dest="drop_broad_findings", action="store_true", default=None
    )
    run.add_argument("--keep-broad-findings", dest="drop_broad_findings", action="store_false")
    run.add_argument("--triage-model")
    run.add_argument("--repeats", type=int)
    run.add_argument("--case", action="append")
    run.add_argument("--api-base")
    run.add_argument("--concurrency", type=int)
    run.add_argument("--timeout", type=int, default=7200)
    run.add_argument(
        "--output",
        type=Path,
        help="store a trial run under this directory and leave the reports alone",
    )
    run.add_argument("--lgtmaybe", help=argparse.SUPPRESS)
    subparsers.add_parser("report", help="regenerate Markdown from stored raw results")
    compare = subparsers.add_parser("compare", help="compare paired diagnostic raw runs")
    compare.add_argument("--baseline", type=Path, required=True)
    compare.add_argument("--variant", type=Path, required=True)
    replay = subparsers.add_parser(
        "replay-filters", help="score one unfiltered raw run as if lgtmaybe's filters were on"
    )
    replay.add_argument("--run", type=Path, required=True)
    replay.add_argument(
        "--pooled", action="store_true", help="include pooled TP, FP, FN and F2 for strict suites"
    )
    replay.add_argument("--min-confidence", type=int, choices=range(11), metavar="0-10", default=5)
    replay.add_argument(
        "--drop-broad-findings", dest="drop_broad_findings", action="store_true", default=True
    )
    replay.add_argument("--keep-broad-findings", dest="drop_broad_findings", action="store_false")
    return parser


def _positive(parser: argparse.ArgumentParser, name: str, value: int) -> None:
    if value < 1:
        parser.error(f"{name} must be at least 1")


def resolve_lgtmaybe_command(requested: str | None) -> list[str]:
    if requested is not None:
        executable = shutil.which(requested)
        if executable is None:
            raise ValueError(f"lgtmaybe executable not found: {requested}")
        return [executable]

    uv = shutil.which("uv")
    if uv is None:
        raise ValueError("uv executable not found; uv is required to install lgtmaybe")

    try:
        preflight = subprocess.run(
            [
                uv,
                "tool",
                "run",
                "--refresh-package",
                "lgtmaybe",
                "lgtmaybe@latest",
                "--version",
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("could not install the latest lgtmaybe release") from exc
    from lgtmaybe_bench.runner import _parse_uv_tool_version

    resolved_version = _parse_uv_tool_version(preflight.stdout)
    if preflight.returncode != 0 or resolved_version is None:
        raise ValueError("could not install the latest lgtmaybe release")
    version = resolved_version.removeprefix("lgtmaybe ")
    return [uv, "tool", "run", "--from", f"lgtmaybe=={version}", "lgtmaybe"]


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path.cwd()
    try:
        if args.command == "report":
            from lgtmaybe_bench.reporting import regenerate_reports

            regenerate_reports(root)
            return
        if args.command == "compare":
            from lgtmaybe_bench.reporting import compare_diagnostic_runs

            baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
            variant = json.loads(args.variant.read_text(encoding="utf-8"))
            print(json.dumps(compare_diagnostic_runs(baseline, variant), indent=2))
            return
        if args.command == "replay-filters":
            from lgtmaybe_bench.replay import replay_filters
            from lgtmaybe_bench.reporting import stored_finding_adjudications

            raw = json.loads(args.run.read_text(encoding="utf-8"))
            report = replay_filters(
                raw,
                pooled=args.pooled,
                min_confidence=args.min_confidence,
                drop_broad_findings=args.drop_broad_findings,
                adjudications=stored_finding_adjudications(root, raw),
            )
            print(json.dumps(report, indent=2))
            return
        from lgtmaybe_bench.profiles import resolve_profile_args

        profile = resolve_profile_args(args)
        _positive(parser, "--repeats", profile.repeats)
        _positive(parser, "--timeout", args.timeout)
        if args.concurrency is not None:
            _positive(parser, "--concurrency", args.concurrency)
        try:
            executable = resolve_lgtmaybe_command(args.lgtmaybe)
        except ValueError as exc:
            parser.error(str(exc))
        from lgtmaybe_bench.runner import execute_benchmark

        execute_benchmark(root, args, executable)
    except (OSError, ValueError) as exc:
        print(f"bench: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
