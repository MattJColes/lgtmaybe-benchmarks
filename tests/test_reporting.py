from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from lgtmaybe_bench.reporting import (
    build_dashboard_data,
    compare_diagnostic_runs,
    regenerate_reports,
    render_dashboard,
    render_detailed_results,
    render_results,
)


def raw(timestamp: str, model: str, caught: bool) -> dict[str, Any]:
    findings = (
        [
            {
                "file": "app.py",
                "line": 1,
                "severity": "high",
                "title": "Bug found",
                "body": "details",
            }
        ]
        if caught
        else []
    )
    return {
        "schema_version": 1,
        "timestamp": timestamp,
        "lgtmaybe_version": "lgtmaybe 1.0",
        "configuration": {
            "provider": "ollama",
            "model": model,
            "reasoning_effort": None,
            "max_tokens": None,
            "max_input_tokens": None,
            "preset": "full",
            "api_base": None,
            "concurrency": 1,
            "timeout": 7200,
            "repeats": 3,
            "cases": ["case"],
            "full_corpus": True,
        },
        "observations": [
            {
                "repeat": 1,
                "case": "case",
                "ground_truth": {
                    "name": "case",
                    "changed_file": "app.py",
                    "expected": [
                        {"label": "bug", "lens": "security", "line": 1, "keywords": ["bug"]}
                    ],
                    "forbidden": [],
                },
                "findings": findings,
                "wall_seconds": 10.0,
                "wall_excluding_truncation_seconds": 2.0,
                "truncation_lenses": ["security"],
                "input_tokens": 100,
                "output_tokens": 20,
                "reasoning_tokens": 5,
                "failures": 0,
            }
        ],
    }


def v2_raw(
    timestamp: str,
    model: str,
    *,
    version: str = "lgtmaybe 2.0",
    profile: str = "canonical-v2",
    full_corpus: bool = True,
) -> dict[str, Any]:
    result = raw(timestamp, model, True)
    result["schema_version"] = 2
    result["run_id"] = f"run-{model}"
    result["status"] = "complete"
    result["lgtmaybe_version"] = version
    config = result["configuration"]
    assert isinstance(config, dict)
    config.update(
        {
            "suite": "v2",
            "profile": profile,
            "profile_canonical": profile in {"canonical-v2", "canonical-breadth"},
            "full_corpus": full_corpus,
        }
    )
    observations = result["observations"]
    assert isinstance(observations, list)
    observation = observations[0]
    assert isinstance(observation, dict)
    observation["observation_id"] = f"obs-{model}"
    ground_truth = observation["ground_truth"]
    assert isinstance(ground_truth, dict)
    ground_truth["language"] = "python"
    ground_truth["clean"] = False
    findings = observation["findings"]
    assert isinstance(findings, list)
    findings[0]["finding_id"] = f"finding-{model}"
    observation["audit"] = {"state": "completed", "path": f"results/audit/{model}.jsonl.gz"}
    return result


def test_diagnostic_comparison_reports_one_setting_and_measured_cost() -> None:
    baseline = v2_raw("2026-02-01T00:00:00Z", "paired")
    baseline["configuration"]["repeats"] = 1
    variant = deepcopy(baseline)
    variant["run_id"] = "run-variant"
    variant["configuration"]["preset"] = "fast"
    baseline["observations"][0]["cost_usd"] = 0.25
    variant["observations"][0]["cost_usd"] = 0.20

    comparison = compare_diagnostic_runs(baseline, variant)

    assert comparison["suite"] == "breadth"
    assert comparison["setting"] == "preset"
    assert comparison["metrics"]["recall"]["baseline"] == 1.0
    assert comparison["metrics"]["cost_usd"]["delta"] == pytest.approx(-0.05)


def test_diagnostic_comparison_rejects_unpaired_runs() -> None:
    baseline = v2_raw("2026-02-01T00:00:00Z", "paired")
    baseline["configuration"]["repeats"] = 1
    variant = deepcopy(baseline)
    variant["configuration"]["preset"] = "fast"
    variant["configuration"]["cases"] = ["another-case"]

    with pytest.raises(ValueError, match="same version, model, cases"):
        compare_diagnostic_runs(baseline, variant)


@pytest.mark.parametrize("duplicate", [False, True])
def test_diagnostic_comparison_rejects_missing_or_duplicate_observations(
    duplicate: bool,
) -> None:
    baseline = v2_raw("2026-02-01T00:00:00Z", "paired")
    baseline["configuration"]["repeats"] = 1
    variant = deepcopy(baseline)
    variant["configuration"]["preset"] = "fast"
    variant["observations"] = variant["observations"] * 2 if duplicate else []

    with pytest.raises(ValueError, match="one observation per case and repeat"):
        compare_diagnostic_runs(baseline, variant)


def test_render_contains_one_per_lens_table() -> None:
    rendered = render_results([raw("2026-01-01T00:00:00Z", "model", True)])

    header = next(line for line in rendered.splitlines() if line.startswith("| date"))
    assert header == (
        "| date | lgtmaybe version | provider | model | score | false positives | security | "
        "correctness | performance | complexity | tests | documentation | deprecation | intent | "
        "ponytail | spec | settings |"
    )
    assert sum(line.startswith("|---") for line in rendered.splitlines()) == 1
    assert "100.0%" in rendered
    for removed in (
        "cases",
        "recall",
        "precision",
        "clean",
        "trunc",
        "failures",
        "wall",
        "in_tok",
        "out_tok",
        "reason_tok",
    ):
        assert removed not in header


def test_render_counts_every_unmatched_finding_as_a_false_positive() -> None:
    run = raw("2026-01-01T00:00:00Z", "noisy", True)
    observations = run["observations"]
    assert isinstance(observations, list)
    observation = observations[0]
    assert isinstance(observation, dict)
    findings = observation["findings"]
    assert isinstance(findings, list)
    findings.append(
        {
            "file": "other.py",
            "line": 99,
            "severity": "high",
            "title": "Plausible uncatalogued issue",
            "body": "Still a benchmark false positive",
        }
    )

    rendered = render_results([run])
    row = next(line for line in rendered.splitlines() if "noisy" in line)

    assert row.split(" | ")[5] == "1"


def test_render_orders_highest_score_first() -> None:
    rendered = render_results(
        [raw("2026-02-01T00:00:00Z", "low", False), raw("2026-01-01T00:00:00Z", "high", True)]
    )

    assert rendered.index("high") < rendered.index("low")


def test_render_orders_score_ties_newest_first() -> None:
    rendered = render_results(
        [raw("2026-01-01T00:00:00Z", "old", True), raw("2026-02-01T00:00:00Z", "new", True)]
    )

    assert rendered.index("new") < rendered.index("old")


def test_readme_merges_prior_versions_into_one_breadth_table() -> None:
    older_key = v2_raw("2026-01-01T00:00:00Z", "old-version", version="lgtmaybe 1.9")
    newest_a = v2_raw("2026-02-02T00:00:00Z", "new-a")
    newest_b = v2_raw("2026-02-01T00:00:00Z", "new-b")
    diagnostic = v2_raw("2026-03-01T00:00:00Z", "diagnostic", profile="diagnostic-full-v1")
    focused = v2_raw("2026-03-02T00:00:00Z", "focused", full_corpus=False)
    incomplete = v2_raw("2026-03-03T00:00:00Z", "incomplete")
    incomplete["status"] = "in_progress"

    rendered = render_results([older_key, newest_a, newest_b, diagnostic, focused, incomplete])

    assert "Comparison key:" not in rendered
    assert "| new-a | lgtmaybe 2.0 |" in rendered
    assert "| new-b | lgtmaybe 2.0 |" in rendered
    assert "| old-version | lgtmaybe 1.9 |" in rendered
    assert rendered.index("new-a") < rendered.index("old-version")
    assert "diagnostic" not in rendered
    assert "focused" not in rendered
    assert "incomplete" not in rendered.split("## Incomplete runs")[0]


def test_readme_ranks_and_limits_across_versions() -> None:
    older = [
        v2_raw(f"2026-01-{day:02d}T00:00:00Z", f"old-{day}", version="lgtmaybe 1.9")
        for day in range(1, 12)
    ]
    newer = [v2_raw(f"2026-02-{day:02d}T00:00:00Z", f"new-{day}") for day in range(1, 12)]

    rendered = render_results(older + newer)
    rows = [line for line in rendered.splitlines() if line.startswith("| 2026-")]

    assert len(rows) == 10
    assert "| new-1 |" not in rendered
    assert not any("| old-" in row for row in rows)
    assert "new-11" in rendered
    assert rendered.index("new-11") < rendered.index("new-2")


def test_v2_leaderboard_exposes_balanced_quality_false_positives_and_audit() -> None:
    run = v2_raw("2026-02-02T00:00:00Z", "model")

    rendered = render_results([run])

    header = next(line for line in rendered.splitlines() if line.startswith("| date"))
    assert header == (
        "| date | provider | model | lgtmaybe | score | est. cost / small PR | "
        "completeness | balanced recall | precision | false positives | clean pass | "
        "adjudication | audit | settings |"
    )
    row = next(line for line in rendered.splitlines() if line.startswith("| 2026-"))
    assert "100.0%" in row
    assert "| 0 |" in row
    assert "| yes |" in row


def test_noncanonical_profiles_never_join_the_canonical_partition() -> None:
    canonical = v2_raw("2026-03-15T00:00:00Z", "ranked")
    diagnostic = v2_raw("2026-04-01T00:00:00Z", "diagnostic", profile="diagnostic-custom-v1")

    rendered = render_results([canonical, diagnostic])

    assert "## Historical breadth — top 10" in rendered
    assert "ranked" in rendered
    assert "diagnostic" not in rendered


def test_dashboard_marks_superseded_and_current_canonical_profiles() -> None:
    stored = v2_raw("2026-03-01T00:00:00Z", "stored-model", profile="canonical-v2")
    renamed = v2_raw("2026-04-01T00:00:00Z", "renamed-model", profile="canonical-breadth")

    data = build_dashboard_data([stored, renamed])

    by_model = {run["model"]: run for run in data["runs"]}
    assert by_model["stored-model"]["canonical"] is False
    assert by_model["renamed-model"]["canonical"] is False
    assert {run["suite"] for run in data["runs"]} == {"breadth"}
    assert {run["profile"] for run in data["runs"]} == {"canonical-breadth"}


def test_dashboard_data_is_deterministic_and_keeps_every_run_class() -> None:
    legacy = raw("2026-01-01T00:00:00Z", "legacy", True)
    canonical = v2_raw("2026-02-01T00:00:00Z", "canonical")
    diagnostic = v2_raw("2026-02-02T00:00:00Z", "diagnostic", profile="diagnostic-full-v1")
    focused = v2_raw("2026-02-03T00:00:00Z", "focused", full_corpus=False)
    incomplete = v2_raw("2026-02-04T00:00:00Z", "incomplete")
    incomplete["status"] = "in_progress"
    runs = [legacy, canonical, diagnostic, focused, incomplete]

    first = build_dashboard_data(runs)
    second = build_dashboard_data(list(reversed(runs)))

    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    by_model = {run["model"]: run for run in first["runs"]}
    assert set(by_model) == {"legacy", "canonical", "diagnostic", "focused", "incomplete"}
    assert by_model["legacy"]["suite"] == "legacy-v1"
    assert by_model["canonical"]["canonical"] is False
    assert by_model["diagnostic"]["profile"] == "diagnostic-full-v1"
    assert by_model["focused"]["focused"] is True
    assert by_model["incomplete"]["status"] == "in_progress"
    assert by_model["canonical"]["metrics"]["balanced_f1"] == 1.0


def test_dashboard_is_labelled_keyboard_sortable_and_has_a_no_script_fallback() -> None:
    html = render_dashboard({"schema_version": 1, "runs": []})

    for control in (
        "search",
        "suite",
        "profile",
        "version",
        "provider",
        "language",
        "lens",
        "audit",
    ):
        assert f'id="{control}"' in html
    assert html.count('<option value="">') == 7
    assert '<button type="button" data-sort="balanced_f1" data-type="number">' in html
    assert "localeCompare(String(right), undefined, {numeric: true})" in html
    assert 'aria-sort="none"' in html
    assert "setAttribute('aria-sort'" in html
    assert "<noscript><p>JavaScript is disabled." in html
    assert '<a href="../RESULTS.md">RESULTS.md</a>' in html


def test_render_complete_row_uses_iso_date() -> None:
    rendered = render_results([raw("2026-08-14T01:44:23Z", "model", True)])

    assert "| 2026-08-14 |" in rendered
    assert "2026-08-14T01:44:23Z" not in rendered


def test_render_omits_incomplete_run() -> None:
    partial = raw("2026-08-14T01:44:23Z", "interrupted", True)
    partial["status"] = "in_progress"

    rendered = render_results([partial])

    assert rendered == "No benchmark runs recorded.\n"


def test_render_excludes_focused_runs_and_keeps_legacy_full_runs() -> None:
    legacy = raw("2026-01-01T00:00:00Z", "legacy-model", False)
    config = legacy["configuration"]
    assert isinstance(config, dict)
    del config["full_corpus"]
    focused = raw("2026-02-01T00:00:00Z", "focused-model", True)
    focused_config = focused["configuration"]
    assert isinstance(focused_config, dict)
    focused_config["full_corpus"] = False
    full = raw("2026-03-01T00:00:00Z", "full-model", True)

    rendered = render_results([legacy, focused, full])

    assert "legacy-model" in rendered
    assert "full-model" in rendered
    assert "focused-model" not in rendered


def test_render_excludes_complete_runs_with_failures() -> None:
    failed = raw("2026-02-01T00:00:00Z", "failed-model", False)
    observations = failed["observations"]
    assert isinstance(observations, list)
    observation = observations[0]
    assert isinstance(observation, dict)
    observation["failures"] = 1

    rendered = render_results([raw("2026-01-01T00:00:00Z", "valid-model", True), failed])

    assert "valid-model" in rendered
    assert "failed-model" not in rendered


def test_default_settings_render_as_dash() -> None:
    rendered = render_results([raw("2026-01-01T00:00:00Z", "defaults", True)])

    row = next(line for line in rendered.splitlines() if "defaults" in line)
    assert row.endswith("| — |")


def test_non_default_settings_render_in_fixed_order() -> None:
    run = raw("2026-01-01T00:00:00Z", "custom", True)
    config = run["configuration"]
    assert isinstance(config, dict)
    config.update(
        {
            "provider": "openai",
            "reasoning_effort": "high",
            "preset": "fast",
            "max_tokens": 512,
            "max_input_tokens": 2000,
            "api_base": "https://example.test/v1",
            "concurrency": 2,
            "repeats": 1,
            "timeout": 30,
        }
    )

    rendered = render_results([run])

    row = next(line for line in rendered.splitlines() if "custom" in line)
    assert row.endswith(
        "| effort high; preset fast; max tokens 512; max input tokens 2000; "
        "api base https://example.test/v1; concurrency 2; repeats 1; timeout 30s |"
    )


def test_custom_profile_reports_overrides_from_its_named_base() -> None:
    run = v2_raw(
        "2026-01-01T00:00:00Z",
        "custom-profile",
        profile="diagnostic-custom-v1",
    )
    config = run["configuration"]
    assert isinstance(config, dict)
    config.update(
        {
            "base_profile": "canonical-breadth",
            "max_tokens": 4096,
            "max_input_tokens": 100_000,
            "preset": "fast",
            "repeats": 1,
            "resolved_profile": {
                "max_tokens": 4096,
                "repeats": 1,
                "preset": "fast",
                "max_input_tokens": 100_000,
                "reasoning_effort": None,
            },
        }
    )

    dashboard = build_dashboard_data([run])

    assert dashboard["runs"][0]["settings"] == "max tokens 4096; repeats 1"


def test_in_progress_run_is_omitted() -> None:
    complete = raw("2026-01-01T00:00:00Z", "finished", True)
    partial = raw("2026-02-01T00:00:00Z", "interrupted", True)
    partial["status"] = "in_progress"

    rendered = render_results([complete, partial])

    assert "finished" in rendered
    assert "interrupted" not in rendered
    assert "Incomplete runs" not in rendered


def test_only_in_progress_runs_render_empty_state() -> None:
    partial = raw("2026-02-01T00:00:00Z", "interrupted", True)
    partial["status"] = "in_progress"

    rendered = render_results([partial])

    assert rendered == "No benchmark runs recorded.\n"


def test_diagnostic_override_survives_a_later_change_to_its_base_profile() -> None:
    run = v2_raw("2026-06-01T00:00:00Z", "diag", profile="diagnostic-custom-v1")
    config = run["configuration"]
    assert isinstance(config, dict)
    config.update(
        {
            "base_profile": "canonical-breadth",
            "diagnostic_overrides": ["reasoning_effort"],
            "reasoning_effort": "low",
            "resolved_profile": {
                "reasoning_effort": "low",
                "preset": "full",
                "max_tokens": None,
                "max_input_tokens": None,
                "repeats": 3,
            },
        }
    )

    settings = build_dashboard_data([run])["runs"][0]["settings"]

    assert settings == "effort low (thinking off)"


def test_ineligible_run_is_retained_but_never_scored_or_ranked() -> None:
    ranked = v2_raw("2026-05-01T00:00:00Z", "ranked")
    abandoned = v2_raw("2026-05-02T00:00:00Z", "abandoned")
    abandoned["status"] = "ineligible"
    abandoned["termination"] = {"case": "case", "classification": "timeout", "repeat": 1}
    runs = [ranked, abandoned]

    rendered = render_results(runs)
    data = build_dashboard_data(runs)
    by_model = {run["model"]: run for run in data["runs"]}

    assert "ranked" in rendered
    assert "abandoned" not in rendered
    assert "abandoned" not in render_detailed_results(data)
    assert by_model["abandoned"]["status"] == "ineligible"
    assert by_model["abandoned"]["canonical"] is False
    assert by_model["abandoned"]["metrics"] is None


def test_status_free_and_complete_runs_render_identically() -> None:
    without_status = raw("2026-01-01T00:00:00Z", "one", True)
    with_status = raw("2026-01-01T00:00:00Z", "one", True)
    with_status["status"] = "complete"

    assert render_results([with_status]) == render_results([without_status])
    assert "Incomplete runs" not in render_results([without_status])


def test_report_regeneration_is_byte_identical_and_bounded(tmp_path: Path) -> None:
    raw_dir = tmp_path / "results" / "raw"
    raw_dir.mkdir(parents=True)
    (raw_dir / "one.json").write_text(json.dumps(raw("2026-01-01T00:00:00Z", "one", True)))
    incomplete = raw("2026-01-02T00:00:00Z", "partial", True)
    incomplete["status"] = "in_progress"
    (raw_dir / "partial.json").write_text(json.dumps(incomplete))
    readme = (
        "# Intro\n\nKeep me.\n\n<!-- BENCH_RESULTS_START -->\n"
        "old\n<!-- BENCH_RESULTS_END -->\n\nTail.\n"
    )
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")

    regenerate_reports(tmp_path)
    first_results = (tmp_path / "RESULTS.md").read_bytes()
    first_readme = (tmp_path / "README.md").read_bytes()
    first_dashboard_data = (tmp_path / "dashboard" / "data.json").read_bytes()
    first_dashboard = (tmp_path / "dashboard" / "index.html").read_bytes()
    regenerate_reports(tmp_path)

    assert (tmp_path / "RESULTS.md").read_bytes() == first_results
    assert (tmp_path / "README.md").read_bytes() == first_readme
    assert (tmp_path / "dashboard" / "data.json").read_bytes() == first_dashboard_data
    assert (tmp_path / "dashboard" / "index.html").read_bytes() == first_dashboard
    assert json.loads(first_dashboard_data)["schema_version"] == 1
    assert b"partial" not in first_results
    assert b"partial" in first_dashboard_data
    assert b'id="results-table"' in first_dashboard
    assert b"Keep me." in first_readme
    assert b"Tail." in first_readme


def context_raw(
    timestamp: str,
    model: str,
    *,
    suite: str = "context-v1",
    profile: str = "context-canonical-v1",
    full_corpus: bool = True,
    status: str = "complete",
) -> dict[str, Any]:
    defect_truth = {
        "name": "python-context-small-v1",
        "changed_file": "orders/pipeline.py",
        "language": "python",
        "expected": [
            {
                "label": "sql-injection @ first-file",
                "lens": "security",
                "file": "orders/pipeline.py",
                "line": 12,
                "keywords": ["sql"],
            }
        ],
        "forbidden": [],
    }
    clean_truth = {
        "name": "python-context-clean-large-v1",
        "changed_file": "orders/pipeline.py",
        "language": "python",
        "clean": True,
        "clean_trap": "broad refactor with no behaviour change",
        "expected": [],
        "forbidden": [],
    }
    caught = [
        {
            "file": "orders/pipeline.py",
            "line": 12,
            "severity": "high",
            "title": "SQL injection in query",
            "body": "interpolates customer_id into the sql query",
        }
    ]
    return {
        "schema_version": 2,
        "run_id": f"context-{model}",
        "status": status,
        "timestamp": timestamp,
        "lgtmaybe_version": "lgtmaybe 2.0",
        "configuration": {
            "provider": "openrouter",
            "model": model,
            "reasoning_effort": None,
            "max_tokens": None,
            "max_input_tokens": 100_000,
            "preset": "full",
            "api_base": None,
            "concurrency": 1,
            "timeout": 7200,
            "repeats": 1,
            "cases": ["python-context-small-v1", "python-context-clean-large-v1"],
            "suite": suite,
            "profile": profile,
            "profile_canonical": False,
            "full_corpus": full_corpus,
        },
        "observations": [
            {
                "repeat": 1,
                "case": "python-context-small-v1",
                "ground_truth": defect_truth,
                "findings": caught,
                "wall_seconds": 30.0,
                "wall_excluding_truncation_seconds": 30.0,
                "truncation_lenses": [],
                "input_tokens": 4_000,
                "output_tokens": 900,
                "reasoning_tokens": 0,
                "failures": 0,
            },
            {
                "repeat": 1,
                "case": "python-context-clean-large-v1",
                "ground_truth": clean_truth,
                "findings": [],
                "wall_seconds": 60.0,
                "wall_excluding_truncation_seconds": 60.0,
                "truncation_lenses": [],
                "input_tokens": 50_000,
                "output_tokens": 0,
                "reasoning_tokens": 0,
                "failures": 0,
            },
        ],
    }


def test_context_readme_omits_case_detail() -> None:
    rendered = render_results([context_raw("2026-08-14T00:00:00Z", "scaler")])

    assert "## Historical long horizon" in rendered
    assert "### Model summary" in rendered
    assert "### Case detail" not in rendered
    assert "python-context-small-v1" not in rendered


def test_context_scaling_section_renders_model_summary() -> None:
    run = context_raw("2026-08-14T00:00:00Z", "scaler")
    observations = run["observations"]
    assert isinstance(observations, list)
    findings = observations[0]["findings"]
    assert isinstance(findings, list)
    findings.append(
        {
            "file": "orders/pipeline.py",
            "line": 200,
            "severity": "medium",
            "title": "Incorrect extra finding",
            "body": "not a planted issue",
        }
    )

    rendered = render_results([run])

    assert (
        "| date | provider | model | lgtmaybe | score | est. cost / 1k lines | completeness | "
        "recall | precision | true positives | false positives |" in rendered
    )
    assert (
        "| 2026-08-14 | openrouter | scaler | lgtmaybe 2.0 | 55.6% (1 run) | — | — | 100.0% | "
        "50.0% | 1 | 1 |" in rendered
    )


def test_context_dashboard_preserves_finding_totals() -> None:
    run = context_raw("2026-08-14T00:00:00Z", "scaler")
    observations = run["observations"]
    assert isinstance(observations, list)
    findings = observations[0]["findings"]
    assert isinstance(findings, list)
    findings.append(
        {
            "file": "orders/pipeline.py",
            "line": 200,
            "severity": "medium",
            "title": "Incorrect extra finding",
            "body": "not a planted issue",
        }
    )

    metrics = build_dashboard_data([run])["runs"][0]["metrics"]

    assert metrics["true_positives"] == 1.0
    assert metrics["false_positives"] == 1.0


def test_detailed_outputs_retain_context_case_metrics() -> None:
    data = build_dashboard_data([context_raw("2026-08-14T00:00:00Z", "scaler")])

    cases = data["runs"][0]["context_cases"]
    assert cases[0] == {
        "case": "python-context-small-v1",
        "recall": 1.0,
        "precision": 1.0,
        "findings": 1.0,
        "input_tokens": 4000,
        "output_tokens": 900,
        "truncated": False,
        "wall_seconds": 30.0,
    }
    markdown = render_detailed_results(data)
    assert "## Context case detail" in markdown
    assert (
        "| 2026-08-14 | openrouter | scaler | python-context-small-v1 | 100.0% | 100.0% | "
        "1 | 4,000 | 900 | no | 30.0 |" in markdown
    )
    html = render_dashboard(data)
    assert 'id="context-case-table"' in html
    assert "run.context_cases" in html
    assert "python-context-small-v1" in html


def test_context_detailed_results_preserve_finding_totals() -> None:
    run = context_raw("2026-08-14T00:00:00Z", "scaler")

    rendered = render_detailed_results(build_dashboard_data([run]))

    assert "| precision | true positives | false positives |" in rendered
    assert "| 100.0% | 1.0 | 0.0 |" in rendered


def test_context_scaling_section_rendering_is_deterministic() -> None:
    runs = [
        context_raw("2026-08-14T00:00:00Z", "scaler"),
        context_raw("2026-08-13T00:00:00Z", "other"),
    ]

    assert render_results(runs) == render_results(runs)


def test_context_model_summary_ranks_by_score() -> None:
    higher = context_raw("2026-08-13T00:00:00Z", "higher")
    lower = context_raw("2026-08-14T00:00:00Z", "lower")
    observations = lower["observations"]
    assert isinstance(observations, list)
    observations[0]["findings"] = []

    rendered = render_results([lower, higher])
    summary = rendered.split("### Model summary\n\n", 1)[1].split("\n\n### Case detail", 1)[0]

    assert summary.index("higher") < summary.index("lower")


def _assert_top_ten(rendered: str) -> None:
    rows = [line for line in rendered.splitlines() if line.startswith("| 2026-")]

    assert len(rows) == 10
    assert "high-10" in rows[0]
    assert "high-0" not in rendered
    assert not any("| low |" in row for row in rows)


def test_context_readme_ranking_shows_top_ten() -> None:
    runs = [
        context_raw(f"2026-01-{index + 1:02d}T00:00:00Z", f"high-{index}") for index in range(11)
    ]
    low = context_raw("2026-01-12T00:00:00Z", "low")
    observations = low["observations"]
    assert isinstance(observations, list)
    observations[0]["findings"] = []

    _assert_top_ten(render_results([*runs, low]))


def test_v2_readme_ranking_shows_top_ten() -> None:
    runs = [v2_raw(f"2026-01-{index + 1:02d}T00:00:00Z", f"high-{index}") for index in range(11)]
    low = v2_raw("2026-01-12T00:00:00Z", "low")
    observations = low["observations"]
    assert isinstance(observations, list)
    observations[0]["findings"] = []

    _assert_top_ten(render_results([*runs, low]))


def test_legacy_readme_ranking_shows_top_ten() -> None:
    runs = [raw(f"2026-01-{index + 1:02d}T00:00:00Z", f"high-{index}", True) for index in range(11)]
    low = raw("2026-01-12T00:00:00Z", "low", False)

    _assert_top_ten(render_results([*runs, low]))


def test_detailed_outputs_keep_rows_excluded_from_readme() -> None:
    runs = [
        context_raw(f"2026-01-{index + 1:02d}T00:00:00Z", f"high-{index}") for index in range(11)
    ]
    low = context_raw("2026-01-12T00:00:00Z", "low")
    observations = low["observations"]
    assert isinstance(observations, list)
    observations[0]["findings"] = []

    data = build_dashboard_data([*runs, low])

    assert len(data["runs"]) == 12
    assert "low" in render_detailed_results(data)
    html = render_dashboard(data)
    assert "low" in html
    assert 'data-sort="true_positives"' in html
    assert "metric(run, 'true_positives')" in html


def test_context_scaling_section_excludes_ineligible_runs() -> None:
    focused = context_raw("2026-08-14T00:00:00Z", "focused", full_corpus=False)
    diagnostic = context_raw("2026-08-14T00:00:00Z", "diag", profile="diagnostic-custom-v1")
    incomplete = context_raw("2026-08-14T00:00:00Z", "partial", status="in_progress")

    for run in (focused, diagnostic, incomplete):
        rendered = render_results([run])
        assert "## Historical long horizon" not in rendered
        assert build_dashboard_data([run])["runs"][0]["context_cases"] == []


def test_fable_run_uses_exact_model_identity() -> None:
    root = Path(__file__).parents[1]
    raw_path = root / "results/raw/20260815-060621-openrouter-anthropic-claude-fable-5.json"
    run = json.loads(raw_path.read_text(encoding="utf-8"))
    run["_source_path"] = raw_path.relative_to(root).as_posix()
    expected_model = "anthropic/claude-fable-5"
    expected_run_id = "20260815-060621-openrouter-anthropic-claude-fable-5"

    assert run["configuration"]["model"] == expected_model
    assert run["run_id"] == expected_run_id == raw_path.stem
    assert all(
        observation["observation_id"].startswith(f"{expected_run_id}:")
        for observation in run["observations"]
    )
    assert all(
        finding["finding_id"].startswith(f"{expected_run_id}:")
        for observation in run["observations"]
        for finding in observation["findings"]
    )
    dashboard_run = build_dashboard_data([run])["runs"][0]
    assert dashboard_run["model"] == expected_model
    assert dashboard_run["run_id"] == expected_run_id
    assert dashboard_run["raw_path"] == raw_path.relative_to(root).as_posix()


def test_context_scaling_section_coexists_with_breadth_leaderboard() -> None:
    runs = [v2_raw("2026-08-14T00:00:00Z", "ranked"), context_raw("2026-08-14T01:00:00Z", "scaler")]

    rendered = render_results(runs)

    assert "## Historical breadth — top 10" in rendered
    assert "## Historical long horizon" in rendered


def test_superseded_context_identifiers_score_identically() -> None:
    stored = context_raw("2026-08-14T00:00:00Z", "scaler")
    renamed = context_raw(
        "2026-08-14T00:00:00Z",
        "scaler",
        suite="long-horizon",
        profile="canonical-long-horizon",
    )

    assert render_results([stored]) == render_results([renamed])
    assert "scaler" in render_results([stored])


def test_superseded_and_current_identifiers_share_one_displayed_name() -> None:
    data = build_dashboard_data(
        [
            context_raw("2026-08-14T00:00:00Z", "stored"),
            context_raw(
                "2026-08-15T00:00:00Z",
                "renamed",
                suite="long-horizon",
                profile="canonical-long-horizon",
            ),
        ]
    )

    assert {run["suite"] for run in data["runs"]} == {"long-horizon"}
    assert {run["profile"] for run in data["runs"]} == {"canonical-long-horizon"}


def test_superseded_breadth_identifiers_rank_together() -> None:
    rendered = render_results(
        [
            v2_raw("2026-03-01T00:00:00Z", "stored", profile="canonical-v2"),
            v2_raw("2026-03-02T00:00:00Z", "renamed", profile="canonical-breadth"),
        ]
    )

    assert "## Historical breadth — top 10" in rendered
    assert "stored" in rendered
    assert "renamed" in rendered


def test_unrecognised_identifiers_are_preserved() -> None:
    data = build_dashboard_data(
        [
            context_raw(
                "2026-08-14T00:00:00Z",
                "diagnostic",
                suite="some-future-suite",
                profile="diagnostic-custom-v1",
            )
        ]
    )

    assert data["runs"][0]["suite"] == "some-future-suite"
    assert data["runs"][0]["profile"] == "diagnostic-custom-v1"


def test_breadth_section_is_identified_by_suite() -> None:
    rendered = render_results([v2_raw("2026-08-16T00:00:00Z", "ranked")])

    assert "## Historical breadth — top 10" in rendered
    assert "`breadth`" in rendered
    assert "`canonical-breadth`" in rendered


def test_validated_breadth_is_the_only_current_leaderboard() -> None:
    old = v2_raw("2026-08-16T00:00:00Z", "historical")
    current = v2_raw("2026-08-17T00:00:00Z", "current")
    current["configuration"]["suite"] = "breadth-validated"

    rendered = render_results([old, current])
    data = build_dashboard_data([old, current])

    assert "## Validated breadth — top 10" in rendered
    assert "## Historical breadth — top 10" in rendered
    assert rendered.index("| current |") < rendered.index("| historical |")
    assert {run["model"]: run["canonical"] for run in data["runs"]} == {
        "historical": False,
        "current": True,
    }


def test_review_option_probe_never_enters_a_leaderboard() -> None:
    diagnostic = v2_raw("2026-08-17T00:00:00Z", "probe", profile="diagnostic-custom-v1")
    diagnostic["configuration"]["suite"] = "review-options"

    assert build_dashboard_data([diagnostic])["runs"][0]["canonical"] is False
    rendered = render_results([diagnostic])
    assert "probe" not in rendered


def test_diagnostic_validated_breadth_run_does_not_replace_empty_leaderboard() -> None:
    diagnostic = v2_raw("2026-08-17T00:00:00Z", "probe", profile="diagnostic-custom-v1")
    diagnostic["configuration"]["suite"] = "breadth-validated"

    rendered = render_results([diagnostic])
    assert "probe" not in rendered
    assert "No complete `breadth-validated` canonical runs yet" in rendered


def test_breadth_section_explains_ranking_order() -> None:
    rendered = render_results([v2_raw("2026-08-16T00:00:00Z", "ranked")])

    assert "ranked by median score across lgtmaybe versions" in rendered
    assert "their ranking is archival" in rendered


def test_long_horizon_section_is_identified_by_suite() -> None:
    rendered = render_results([context_raw("2026-08-16T00:00:00Z", "scaler")])

    assert "## Historical long horizon — top 10" in rendered


def test_validated_long_horizon_is_separate_from_historical_runs() -> None:
    historical = context_raw("2026-08-16T00:00:00Z", "historical")
    current = context_raw("2026-08-17T00:00:00Z", "current")
    current["configuration"]["suite"] = "long-horizon-validated"

    rendered = render_results([historical, current])

    assert "## Validated long horizon — top 10" in rendered
    assert "## Historical long horizon — top 10" in rendered
    assert rendered.index("| current |") < rendered.index("| historical |")
    assert "## Context scaling" not in rendered


def test_both_sections_disclaim_cross_suite_ranking() -> None:
    rendered = render_results(
        [
            v2_raw("2026-08-16T00:00:00Z", "ranked"),
            context_raw("2026-08-16T01:00:00Z", "scaler"),
        ]
    )

    breadth, long_horizon = rendered.split("## Historical long horizon", 1)
    assert "not comparable" in breadth
    assert "not comparable" in long_horizon


def _with_calls(run: dict[str, Any], calls: list[dict[str, Any]]) -> dict[str, Any]:
    observations = list(run["observations"])
    observations[0] = {**observations[0], "calls": calls}
    return {**run, "observations": observations}


def test_a_run_whose_calls_mostly_failed_is_scored_down() -> None:
    """A lens call that returned nothing is invisible to precision, so without
    the completeness factor a run scored on its few surviving findings can
    outrank one that found far more. Measured on the stored corpus,
    `z-ai/glm-4.7-flash` failed to parse 73.8% of its calls and still scored
    50.0%, above a run that found 24 planted bugs to its 14."""
    complete = _with_calls(
        raw("2026-01-01T00:00:00Z", "complete", True),
        [{"findings": 1, "label": "security"}, {"findings": 0, "label": "tests"}],
    )
    degraded = _with_calls(
        raw("2026-02-01T00:00:00Z", "degraded", True),
        [{"findings": 1, "label": "security"}, {"findings": None, "label": "tests"}],
    )

    rendered = render_results([complete, degraded])

    assert rendered.index("complete") < rendered.index("degraded"), (
        "identical findings, but half the degraded run's calls returned nothing"
    )


def test_the_completeness_factor_is_shown_not_just_applied() -> None:
    """Baked invisibly into one number, a reader cannot tell a low score from a
    run that barely executed."""
    run = _with_calls(
        raw("2026-01-01T00:00:00Z", "partial", True),
        [{"findings": 1, "label": "security"}, {"findings": None, "label": "tests"}],
    )

    rendered = render_detailed_results(build_dashboard_data([run]))

    assert "completeness" in rendered
    assert "50.0%" in rendered


def test_non_review_stage_failure_is_reported_without_reducing_completeness() -> None:
    run = _with_calls(
        raw("2026-01-01T00:00:00Z", "stage-error", True),
        [
            {"label": "security", "findings": 1, "error": None},
            {"label": "reflect", "findings": None, "error": "timeout"},
        ],
    )

    data = build_dashboard_data([run])
    metrics = data["runs"][0]["metrics"]
    assert metrics["completeness"] == 1.0
    assert metrics["stage_failures"] == {"reflect": 1}
    assert "| stage-error |" in render_detailed_results(data)


def test_a_run_that_cannot_report_its_calls_is_marked_not_assumed_complete() -> None:
    """None, not 100%: an unmeasured run must not read as a complete one."""
    data = build_dashboard_data([raw("2026-01-01T00:00:00Z", "unmeasured", True)])
    rendered = render_detailed_results(data)

    assert "completeness" in rendered
    assert data["runs"][0]["metrics"]["completeness"] is None


def test_a_recovered_lens_does_not_scale_the_score_down() -> None:
    """lgtmaybe retries a truncated call under the same lens label. Once the
    retry returns findings no lens was lost, so the score is not reduced, but
    the failed attempt stays visible as call completeness."""
    run = _with_calls(
        raw("2026-01-01T00:00:00Z", "recovered", True),
        [
            {"label": "security", "findings": None, "truncated": True, "elapsed_seconds": 1.0},
            {"label": "security", "findings": 1},
            {"label": "tests", "findings": 0},
        ],
    )
    baseline = _with_calls(
        raw("2026-01-01T00:00:00Z", "baseline", True),
        [{"label": "security", "findings": 1}, {"label": "tests", "findings": 0}],
    )

    data = build_dashboard_data([run, baseline])
    metrics = {item["model"]: item["metrics"] for item in data["runs"]}

    assert metrics["recovered"]["completeness"] == 1.0
    assert metrics["recovered"]["balanced_f1"] == metrics["baseline"]["balanced_f1"]
    assert metrics["recovered"]["call_completeness"] == pytest.approx(2 / 3)
    rendered = render_detailed_results(data)
    assert "call completeness" in rendered
    assert "66.7%" in rendered


def test_breadth_scales_by_lens_completeness() -> None:
    run = _with_calls(
        v2_raw("2026-08-16T00:00:00Z", "breadth-recovered"),
        [
            {"label": "security", "findings": None, "truncated": True, "elapsed_seconds": 1.0},
            {"label": "security", "findings": 1},
        ],
    )
    metrics = build_dashboard_data([run])["runs"][0]["metrics"]

    assert metrics["completeness"] == 1.0
    assert metrics["call_completeness"] == pytest.approx(1 / 2)


_EXTRA_FINDING = {
    "file": "orders/pipeline.py",
    "line": 200,
    "severity": "medium",
    "title": "Incorrect extra finding",
    "body": "not a planted issue",
}


def _repeated(run: dict[str, Any], *findings: list[dict[str, Any]]) -> dict[str, Any]:
    """Repeat the defect case once per findings list; the clean case stays silent."""
    template = list(run["observations"])
    observations = [
        {**observation, "repeat": repeat, "findings": found if index == 0 else []}
        for repeat, found in enumerate(findings, start=1)
        for index, observation in enumerate(template)
    ]
    configuration = {**run["configuration"], "repeats": len(findings)}
    return {**run, "configuration": configuration, "observations": observations}


def _three_repeat_run(model: str = "repeated") -> dict[str, Any]:
    run = context_raw(
        "2026-12-07T00:00:00Z",
        model,
        suite="long-horizon-validated",
        profile="canonical-long-horizon",
    )
    caught = run["observations"][0]["findings"]
    # Scores 100%, 0% and 55.6%: median 55.6%, recall 100% [0–100%], precision 100% [50–100%].
    return _repeated(run, caught, [], [*caught, _EXTRA_FINDING])


def test_three_repeat_long_horizon_run_reports_median_only() -> None:
    rendered = render_results([_three_repeat_run()])

    assert (
        "| 2026-12-07 | openrouter | repeated | lgtmaybe 2.0 | 55.6% | — | — | 100.0% | 100.0% |"
        in rendered
    )
    assert "–" not in rendered.partition("| repeated |")[2].partition("\n")[0]


def test_single_repeat_long_horizon_run_is_listed_and_marked() -> None:
    single = context_raw(
        "2026-12-01T00:00:00Z",
        "single",
        suite="long-horizon-validated",
        profile="canonical-long-horizon",
    )

    rendered = render_results([_three_repeat_run(), single])

    assert "| single | lgtmaybe 2.0 | 100.0% (1 run) |" in rendered
    assert rendered.count("| 2026-12-") == 2


def test_long_horizon_ranks_by_median_not_best_repeat() -> None:
    template = context_raw(
        "2026-12-07T00:00:00Z",
        "lucky",
        suite="long-horizon-validated",
        profile="canonical-long-horizon",
    )
    caught = template["observations"][0]["findings"]
    lucky = _repeated(template, caught, [], [])
    steady = _repeated(
        context_raw(
            "2026-12-01T00:00:00Z",
            "steady",
            suite="long-horizon-validated",
            profile="canonical-long-horizon",
        ),
        [*caught, _EXTRA_FINDING],
    )

    rendered = render_results([lucky, steady])

    assert rendered.index("| steady |") < rendered.index("| lucky |")


def test_all_runs_table_and_dashboard_show_one_score_and_single_repeats() -> None:
    single = context_raw(
        "2026-12-01T00:00:00Z",
        "single",
        suite="long-horizon-validated",
        profile="canonical-long-horizon",
    )
    data = build_dashboard_data([_three_repeat_run(), single])
    metrics = {run["model"]: run["metrics"] for run in data["runs"]}

    assert metrics["repeated"]["repeats"] == 3
    assert metrics["repeated"]["score_min"] == 0.0
    assert metrics["repeated"]["score_max"] == 1.0
    assert metrics["single"]["repeats"] == 1
    markdown = render_detailed_results(data)
    assert "| complete | 55.6% |" in markdown
    assert "| complete | 100.0% (1 run) |" in markdown
    html = render_dashboard(data)
    assert "m.score_min" not in html
    assert "(1 run)" in html


def test_architecture_breadth_section_is_absent_without_a_v2_run() -> None:
    current = v2_raw("2026-08-17T00:00:00Z", "current")
    current["configuration"]["suite"] = "breadth-validated"

    rendered = render_results([current])

    assert "with architecture" not in rendered
    assert "breadth-validated-v2" not in rendered


def test_architecture_breadth_runs_rank_in_their_own_section() -> None:
    published = v2_raw("2026-08-17T00:00:00Z", "published")
    published["configuration"]["suite"] = "breadth-validated"
    architecture = v2_raw("2026-08-18T00:00:00Z", "architecture")
    architecture["configuration"]["suite"] = "breadth-validated-v2"

    rendered = render_results([published, architecture])
    data = build_dashboard_data([published, architecture])

    v2_section = rendered.index(
        "## Validated breadth with architecture and feature completeness — top 10"
    )
    v1_section = rendered.index("## Validated breadth — top 10")
    assert v2_section < rendered.index("| architecture |") < v1_section
    assert v1_section < rendered.index("| published |")
    assert "`breadth-validated-v2`" in rendered
    runs = {run["model"]: run for run in data["runs"]}
    assert runs["architecture"]["canonical"] is True
    assert runs["architecture"]["metrics"]["score_kind"] == "balanced_f1"


def test_architecture_breadth_diagnostic_run_stays_out_of_rankings() -> None:
    diagnostic = v2_raw("2026-08-18T00:00:00Z", "probe", profile="diagnostic-custom-v1")
    diagnostic["configuration"]["suite"] = "breadth-validated-v2"

    rendered = render_results([diagnostic])

    assert "probe" not in rendered
    assert build_dashboard_data([diagnostic])["runs"][0]["canonical"] is False


def _feature_completeness_run(value: object) -> dict[str, Any]:
    run = v2_raw("2026-01-01T00:00:00Z", "lens-switch", profile="diagnostic-custom-v1")
    config = run["configuration"]
    assert isinstance(config, dict)
    config.update(
        {
            "base_profile": "canonical-breadth",
            "feature_completeness": value,
            "resolved_profile": {"feature_completeness": True},
        }
    )
    return run


def test_turned_off_feature_completeness_is_named_in_settings() -> None:
    dashboard = build_dashboard_data([_feature_completeness_run(False)])

    assert "feature-completeness off" in dashboard["runs"][0]["settings"]


@pytest.mark.parametrize("value", [True, "unsupported"])
def test_default_or_unsupported_feature_completeness_is_not_a_setting(value: object) -> None:
    dashboard = build_dashboard_data([_feature_completeness_run(value)])

    assert "feature-completeness" not in dashboard["runs"][0]["settings"]


def test_diagnostic_comparison_accepts_the_feature_completeness_switch() -> None:
    baseline = v2_raw("2026-02-01T00:00:00Z", "paired")
    baseline["configuration"]["repeats"] = 1
    baseline["configuration"]["feature_completeness"] = True
    variant = deepcopy(baseline)
    variant["run_id"] = "run-variant"
    variant["configuration"]["feature_completeness"] = False

    comparison = compare_diagnostic_runs(baseline, variant)

    assert comparison["setting"] == "feature_completeness"


def _filter_run(min_confidence: object, drop_broad: object) -> dict[str, object]:
    run = v2_raw("2026-01-01T00:00:00Z", "filter-switch", profile="diagnostic-custom-v1")
    config = run["configuration"]
    assert isinstance(config, dict)
    config.update(
        {
            "base_profile": "canonical-breadth",
            "min_confidence": min_confidence,
            "drop_broad_findings": drop_broad,
            "resolved_profile": {"min_confidence": 0, "drop_broad_findings": False},
        }
    )
    return run


def test_turned_on_review_filters_are_named_in_settings() -> None:
    settings = build_dashboard_data([_filter_run(5, True)])["runs"][0]["settings"]

    assert "min confidence 5" in settings
    assert "broad findings dropped" in settings


@pytest.mark.parametrize(
    ("min_confidence", "drop_broad"), [(0, False), ("unsupported", "unsupported")]
)
def test_unfiltered_or_unsupported_review_filters_are_not_a_setting(
    min_confidence: object, drop_broad: object
) -> None:
    settings = build_dashboard_data([_filter_run(min_confidence, drop_broad)])["runs"][0][
        "settings"
    ]

    assert "confidence" not in settings
    assert "broad" not in settings


@pytest.mark.parametrize(
    ("setting", "baseline_value", "variant_value"),
    [("min_confidence", 0, 5), ("drop_broad_findings", False, True)],
)
def test_diagnostic_comparison_accepts_one_review_filter(
    setting: str, baseline_value: object, variant_value: object
) -> None:
    baseline = v2_raw("2026-02-01T00:00:00Z", "paired")
    baseline["configuration"]["repeats"] = 1
    baseline["configuration"]["min_confidence"] = 0
    baseline["configuration"]["drop_broad_findings"] = False
    variant = deepcopy(baseline)
    variant["run_id"] = "run-variant"
    baseline["configuration"][setting] = baseline_value
    variant["configuration"][setting] = variant_value

    comparison = compare_diagnostic_runs(baseline, variant)

    assert comparison["setting"] == setting


def test_v2_feature_completeness_recall_is_its_own_lens_beside_call_completeness() -> None:
    case = json.loads(
        Path("corpus/python-feature-completeness-gap-v1/case.json").read_text(encoding="utf-8")
    )
    target = case["expected"][0]
    run = v2_raw("2026-08-18T00:00:00Z", "lens-recall", profile="canonical-breadth")
    run["configuration"]["suite"] = "breadth-validated-v2"
    observation = run["observations"][0]
    observation["case"] = case["name"]
    observation["ground_truth"] = case
    observation["findings"] = [
        {
            "file": target["file"],
            "line": target["line"] + 1,
            "severity": "medium",
            "title": "Route map misses Provider.ZAI",
            "body": "model_route raises KeyError for every zai review.",
            "finding_id": "finding-lens-recall",
        }
    ]

    metrics = build_dashboard_data([run])["runs"][0]["metrics"]

    assert metrics["per_lens"]["feature-completeness"] == 1.0
    assert "completeness" in metrics
    assert "completeness" not in metrics["per_lens"]


def _long_horizon_v2_run(model: str) -> dict[str, object]:
    return context_raw(
        "2026-12-16T00:00:00Z",
        model,
        suite="long-horizon-validated-v2",
        profile="canonical-long-horizon",
    )


def test_long_horizon_v2_runs_get_their_own_section() -> None:
    published = context_raw(
        "2026-12-07T00:00:00Z",
        "published",
        suite="long-horizon-validated",
        profile="canonical-long-horizon",
    )

    rendered = render_results([published, _long_horizon_v2_run("broadened")])

    v2_heading = "## Validated long horizon with broadened targets — top 10"
    v1_heading = "## Validated long horizon — top 10"
    assert v2_heading in rendered
    assert v1_heading in rendered
    v2_section, _, v1_section = rendered.partition(v1_heading)
    assert "| broadened |" in v2_section
    assert "| broadened |" not in v1_section
    assert "| published |" in v1_section
    assert "`long-horizon-validated-v2`" in v2_section


def test_long_horizon_v2_run_alone_keeps_the_published_placeholder() -> None:
    rendered = render_results([_long_horizon_v2_run("broadened")])

    assert "## Validated long horizon with broadened targets — top 10" in rendered
    assert "No complete `long-horizon-validated` runs yet." in rendered


def test_long_horizon_v2_dashboard_data_has_context_cases() -> None:
    data = build_dashboard_data([_long_horizon_v2_run("broadened")])

    assert data["runs"][0]["context_cases"]


def test_markdown_reports_show_only_lgtmaybe_4_runs(tmp_path: Path) -> None:
    raw_dir = tmp_path / "results" / "raw"
    raw_dir.mkdir(parents=True)
    old = raw("2026-01-01T00:00:00Z", "old-model", True)
    old["lgtmaybe_version"] = "lgtmaybe 3.1.8"
    new = raw("2026-01-02T00:00:00Z", "new-model", True)
    new["lgtmaybe_version"] = "lgtmaybe 4.0.0"
    (raw_dir / "old.json").write_text(json.dumps(old))
    (raw_dir / "new.json").write_text(json.dumps(new))
    (tmp_path / "README.md").write_text(
        "<!-- BENCH_RESULTS_START -->\n<!-- BENCH_RESULTS_END -->\n", encoding="utf-8"
    )

    regenerate_reports(tmp_path)

    readme = (tmp_path / "README.md").read_text()
    results = (tmp_path / "RESULTS.md").read_text()
    dashboard_data = (tmp_path / "dashboard" / "data.json").read_text()
    assert "new-model" in readme and "new-model" in results
    assert "old-model" not in readme and "old-model" not in results
    assert "old-model" in dashboard_data and "new-model" in dashboard_data


def test_harder_breadth_runs_lead_the_breadth_sections() -> None:
    architecture = v2_raw("2026-08-18T00:00:00Z", "architecture")
    architecture["configuration"]["suite"] = "breadth-validated-v2"
    harder = v2_raw("2026-08-19T00:00:00Z", "harder")
    harder["configuration"]["suite"] = "breadth-validated-v3"

    rendered = render_results([architecture, harder])
    runs = {run["model"]: run for run in build_dashboard_data([architecture, harder])["runs"]}

    v3_section = rendered.index("## Validated breadth with harder targets and decoys — top 10")
    v2_section = rendered.index(
        "## Validated breadth with architecture and feature completeness — top 10"
    )
    assert v3_section < rendered.index("| harder |") < v2_section
    assert v2_section < rendered.index("| architecture |")
    assert "`breadth-validated-v3`" in rendered
    assert runs["harder"]["canonical"] is True
    assert runs["harder"]["metrics"]["score_kind"] == "balanced_f1"


def _with_duplicate_catch(run: dict[str, Any]) -> dict[str, Any]:
    findings = run["observations"][0]["findings"]
    findings.append({**findings[0], "line": 13, "title": "SQL built by interpolation"})
    return run


@pytest.mark.parametrize(
    ("suite", "precision"),
    [
        ("long-horizon-validated-v2", 0.5),
        ("long-horizon-validated-v3", 1.0),
        ("long-horizon-validated-v4", 1.0),
    ],
)
def test_only_newer_suites_leave_duplicates_out_of_precision(suite: str, precision: float) -> None:
    run = _with_duplicate_catch(
        context_raw("2026-12-16T00:00:00Z", "dup", suite=suite, profile="canonical-long-horizon")
    )

    metrics = build_dashboard_data([run])["runs"][0]["metrics"]

    assert metrics["precision"] == pytest.approx(precision)


def test_cross_file_long_horizon_runs_lead_the_long_horizon_sections() -> None:
    cross_file = context_raw(
        "2026-12-17T00:00:00Z",
        "cross-file",
        suite="long-horizon-validated-v3",
        profile="canonical-long-horizon",
    )

    rendered = render_results([_long_horizon_v2_run("broadened"), cross_file])

    v3_heading = "## Validated long horizon with cross-file bugs — top 10"
    v2_heading = "## Validated long horizon with broadened targets — top 10"
    assert rendered.index(v3_heading) < rendered.index(v2_heading)
    v3_section, _, rest = rendered.partition(v2_heading)
    assert "| cross-file |" in v3_section and "| broadened |" not in v3_section
    assert "| cross-file |" not in rest
    assert "`long-horizon-validated-v3`" in v3_section


def test_long_chain_runs_are_ranked_apart_from_cross_file_runs() -> None:
    runs = [
        context_raw("2026-12-17T00:00:00Z", model, suite=suite, profile="canonical-long-horizon")
        for model, suite in (
            ("two-part", "long-horizon-validated-v3"),
            ("long-chain", "long-horizon-validated-v4"),
        )
    ]

    rendered = render_results(runs)

    v4_section, v3_heading, v3_section = rendered.partition(
        "## Validated long horizon with cross-file bugs — top 10"
    )
    assert v3_heading
    assert "## Validated long horizon with longer bug chains — top 10" in v4_section
    assert "| long-chain |" in v4_section and "| two-part |" not in v4_section
    assert "| two-part |" in v3_section and "| long-chain |" not in v3_section
    assert "est. cost / 1k lines" in v4_section


@pytest.mark.parametrize(("caught_at_largest", "passes"), [(6, "yes"), (5, "no")])
def test_long_chain_runs_pass_only_by_finding_enough_bugs_at_every_size(
    caught_at_largest: int, passes: str
) -> None:
    run = context_raw(
        "2026-12-17T00:00:00Z",
        "reviewer",
        suite="long-horizon-validated-v4",
        profile="canonical-long-horizon",
    )
    template = next(o for o in run["observations"] if o["ground_truth"]["expected"])
    entry, found = template["ground_truth"]["expected"][0], template["findings"][0]
    places = [10 * number for number in range(1, 9)]
    run["observations"] = [
        {
            **template,
            "case": name,
            "ground_truth": {
                **template["ground_truth"],
                "name": name,
                "expected": [{**entry, "label": str(line), "line": line} for line in places],
            },
            "findings": [{**found, "line": line} for line in places[:caught]],
        }
        for name, caught in (("small", 8), ("largest", caught_at_largest))
    ]

    row = next(line for line in render_results([run]).splitlines() if "| reviewer |" in line)

    assert row.split(" | ")[5] == passes


@pytest.mark.parametrize(
    ("suite", "precision"), [("breadth-validated-v2", 1.0), ("breadth-validated-v3", 0.5)]
)
def test_only_newer_breadth_suites_count_distant_findings(suite: str, precision: float) -> None:
    run = v2_raw("2026-12-16T00:00:00Z", "far")
    run["configuration"]["suite"] = suite
    findings = run["observations"][0]["findings"]
    findings.append({**findings[0], "finding_id": "far-away", "line": 90, "title": "Naming nit"})

    metrics = build_dashboard_data([run])["runs"][0]["metrics"]

    assert metrics["precision"] == pytest.approx(precision)


def _priced_repository(root: Path, runs: list[dict[str, Any]]) -> None:
    raw_dir = root / "results" / "raw"
    raw_dir.mkdir(parents=True)
    for index, run in enumerate(runs):
        (raw_dir / f"{index}.json").write_text(json.dumps(run), encoding="utf-8")
    entry = {"date": "2026-12-01", "input_per_million": 100, "output_per_million": 0}
    prices = {"dear": [{**entry, "input_per_million": 1000}], "cheap": [entry]}
    (root / "results" / "prices.json").write_text(
        json.dumps({"priced_as": {"me/build": "cheap"}, "prices": prices}), encoding="utf-8"
    )
    (root / "README.md").write_text(
        "<!-- BENCH_RESULTS_START -->\n<!-- BENCH_RESULTS_END -->\n", encoding="utf-8"
    )


def _current(run: dict[str, Any], suite: str, profile: str) -> dict[str, Any]:
    run["lgtmaybe_version"] = "lgtmaybe 4.1.0"
    run["configuration"].update(suite=suite, profile=profile)
    for observation in run["observations"]:
        observation["input_tokens"] = 1000
    return run


def _rows(path: Path, model: str) -> str:
    return next(line for line in path.read_text().splitlines() if f"| {model} |" in line)


def test_breadth_reports_show_cost_per_small_pr_and_best_value(tmp_path: Path) -> None:
    runs = [
        _current(v2_raw("2026-12-15T00:00:00Z", model), "breadth-validated-v3", "canonical-breadth")
        for model in ("dear", "me/build", "unpriced")
    ]
    _priced_repository(tmp_path, runs)

    regenerate_reports(tmp_path)

    readme = tmp_path / "README.md"
    assert "| $1.00 |" in _rows(readme, "dear")
    assert "| $0.10 (best value) |" in _rows(readme, "me/build")
    assert "| 100.0% | — |" in _rows(readme, "unpriced")
    assert "`me/build` is priced as `cheap`." in readme.read_text()
    assert "| $0.10 / small PR | cheap |" in _rows(tmp_path / "RESULTS.md", "me/build")
    data = json.loads((tmp_path / "dashboard" / "data.json").read_text())
    assert {run["model"]: run["cost"] and run["cost"]["usd"] for run in data["runs"]} == {
        "dear": pytest.approx(1.0),
        "me/build": pytest.approx(0.1),
        "unpriced": None,
    }


def test_long_horizon_reports_show_cost_per_thousand_changed_lines(tmp_path: Path) -> None:
    run = _current(
        context_raw("2026-12-15T00:00:00Z", "cheap"),
        "long-horizon-validated-v3",
        "canonical-long-horizon",
    )
    _priced_repository(tmp_path, [run])
    for observation in run["observations"]:
        for side, content in (("base", ""), ("changed", "x\n" * 50)):
            directory = tmp_path / "corpus" / observation["case"] / side
            directory.mkdir(parents=True)
            (directory / "a.py").write_text(content, encoding="utf-8")

    regenerate_reports(tmp_path)

    assert "| $2.00 (best value) |" in _rows(tmp_path / "README.md", "cheap")


def _coverage_run(
    model: str, bugs: int, gaps: int, noise: int = 0, cost: float = 1.0
) -> dict[str, Any]:
    run = context_raw(
        "2026-12-19T00:00:00Z",
        model,
        suite="long-horizon-validated-v4.1",
        profile="canonical-long-horizon",
    )
    run["_cost"] = {"unit": "1k lines", "usd": cost, "price_date": "2026-12-19", "listing": model}
    obs = run["observations"][0]
    truth = obs["ground_truth"]
    entry = truth["expected"][0]
    finding = obs["findings"][0]
    truth["expected"] = [
        {**entry, "line": i * 10, "label": str(i), "lens": lens}
        for i, lens in enumerate(["security"] * 8 + ["tests", "spec"], 1)
    ]
    run["observations"] = [
        {
            **obs,
            "case": size,
            "findings": [
                {**finding, "line": 10 * i}
                for i in [*range(1, 1 + (bugs if size == "xl" else 8)), *range(9, 9 + gaps)]
            ],
        }
        for size in ["small", "medium", "large", "xl"]
    ] + [{**run["observations"][1], "findings": [finding] * noise}]
    return run


def test_coverage_pass_and_gap_counts_are_independent() -> None:
    data = build_dashboard_data([_coverage_run("fails", 5, 2), _coverage_run("passes", 6, 0)])
    by_model = {row["model"]: row["metrics"] for row in data["runs"]}
    assert by_model["fails"]["handles_large_prs"] is False
    assert by_model["fails"]["test_gaps"] == 8
    assert by_model["passes"]["handles_large_prs"] is True
    assert by_model["passes"]["test_gaps"] == 0
    assert by_model["passes"]["coverage_rank"] == 1
    assert by_model["fails"]["coverage_rank"] == 2
    assert "Test gaps" in render_dashboard(data)
    assert "test gaps" in render_detailed_results(data)


def test_coverage_ranking_orders_pass_then_gaps_then_noise_then_cost() -> None:
    runs = [
        _coverage_run("fails", 5, 2),
        _coverage_run("quiet", 8, 0),
        _coverage_run("noisy", 8, 1, 2),
        _coverage_run("pricey", 6, 1, 0, 2),
        _coverage_run("cheap", 6, 1),
    ]
    report = render_results(runs)
    assert [row.split(" | ")[2] for row in report.splitlines() if row.startswith("| 2026")] == [
        "cheap",
        "pricey",
        "noisy",
        "quiet",
        "fails",
    ]
    assert "est. cost / 1k lines" in report


def test_coverage_breadth_is_ranked_separately() -> None:
    runs = [
        _current(
            v2_raw("2026-12-19T00:00:00Z", version),
            f"breadth-validated-{version}",
            "canonical-breadth",
        )
        for version in ("v3", "v3.1", "v3.2", "v3.3")
    ]
    report = render_results(runs)
    assert (
        report.index("`breadth-validated-v3.3`")
        < report.index("| v3.3 |")
        < report.index("`breadth-validated-v3.2`")
        < report.index("`breadth-validated-v3.1`")
        < report.index("| v3.1 |")
        < report.index("`breadth-validated-v3`")
    )
    assert all(row["canonical"] for row in build_dashboard_data(runs)["runs"])


def test_coverage_uses_per_size_median_and_ignores_duplicate_gap_reports() -> None:
    run = _coverage_run("median", 6, 1)
    run["configuration"]["repeats"] = 3
    run["observations"] = [
        {**obs, "repeat": repeat, "findings": obs["findings"] + obs["findings"][-1:]}
        for repeat, (bugs, gaps) in enumerate([(5, 2), (6, 1), (6, 0)], 1)
        for obs in _coverage_run("median", bugs, gaps)["observations"]
    ]
    metrics = build_dashboard_data([run])["runs"][0]["metrics"]
    assert metrics["handles_large_prs"] is True
    assert metrics["test_gaps"] == 4
    assert metrics["false_positives"] == 0
