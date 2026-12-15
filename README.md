# lgtmaybe-bench

Repeatable benchmarks for [lgtmaybe](https://github.com/MattJColes/lgtmaybe), measuring findings, false positives, token use, truncation, and run time.

## The two benchmarks

The two benchmarks measure different properties. Compare models within a suite, not across suites.

| suite | question | corpus |
|---|---|---|
| `long-horizon-validated` | Does recall hold up as the diff grows? | Five Python cases with increasing diff size. Four plant the same eight bugs; the fifth is clean. |
| `long-horizon-validated-v2` | The same question, scored more fairly. | The same five cases. The four with bugs are `-v3` copies with more keywords, and three targets also accept a nearby line that is part of the same bug, such as the list declaration a fix changes. |
| `breadth-validated` | Does the review catch different kinds of issues across languages? | 32 runnable changes across seven programming languages, GitHub Actions, and Terraform. They include 70 independent language/lens targets and nine clean changes. |
| `breadth-validated-v2` | The same question, with lgtmaybe's architecture and feature-completeness lenses. | The 32 `breadth-validated` changes plus 21 more: 83 independent language/lens targets and 17 clean changes. Dart has no feature-completeness target because lgtmaybe cannot parse Dart, so its feature-completeness case is clean. 21 of the 32 changes are `-v3` copies with more keywords, so a finding that names the bug in other words still counts. |

Published `long-horizon` and `breadth` runs remain visible as historical results. Their cases have known validation problems, so compare new models within the validated suites instead.

Each suite has its own leaderboard below.

## Running the benchmark

Install dependencies and run one canonical long-horizon benchmark:

```sh
uv sync --python 3.12
uv run bench run --provider openrouter --model google/gemini-3.8-flash --suite long-horizon-validated-v2 --profile canonical-long-horizon
uv run bench report
```

`canonical-long-horizon` uses lgtmaybe's full preset, three repeats per case, a 100,000-token input cap, and no output-token cap. The leaderboard ranks each run by its median score and shows the [min–max] range, as breadth does. A full run therefore takes about three times as long as before. A new run uses the latest stable lgtmaybe release, so it may differ from historical rows made with older versions.

To run the breadth suite (`breadth-validated-v2` is the default for `bench run`):

```sh
uv run bench run --provider openrouter --model google/gemini-3.8-flash --suite breadth-validated-v2 --profile canonical-breadth
```

`breadth-validated-v2` needs an lgtmaybe release with the feature-completeness lens. On an older release the run stops before any model call, so no cell is scored as missed. Use `--suite breadth-validated` to run the previous suite.

A feature-completeness case adds a member to a set, such as an enum value, and leaves one unchanged file that lists the other members without it. That file is the target. Each case also has a trap: a listing whose default branch is already right for the new member.

`canonical-breadth` uses the fast preset, three repeats, a 16,384-token output cap per provider call, and explicit `low` reasoning effort. The output cap and 100,000-token input cap limit oversized calls. A call that hits a cap is recorded as truncation evidence. Setting reasoning effort explicitly avoids provider defaults that can consume the context before the model returns parseable findings.

Long-horizon runs recorded before 2026-12-07 used one repeat (`profile_schema_version` 1) and are marked `(1 run)`; one long-horizon run is too noisy to separate models that sit within a few points of each other. Runs from `profile_schema_version` 2 use three repeats. Both generations keep the `canonical-long-horizon` ID and rank together, each raw result as its own row.

Historical breadth runs used both provider-resolved reasoning (`profile_schema_version` 1) and explicit `low` reasoning (`profile_schema_version` 2). Their raw results retain the actual setting. They do not share a leaderboard with `breadth-validated`.

Each run uses `uv` to fetch and cache the latest stable lgtmaybe release. Set the provider's usual credentials in your environment; they are not written to raw results. For example, in PowerShell:

```powershell
$env:OPENAI_API_KEY = "..."
uv run bench run --provider openai --model gpt-5.5 --suite long-horizon-validated-v2 --profile canonical-long-horizon
```

Full runs can cost provider money and take hours. To try one case first, add `--case <case-name> --repeats 1`, then inspect its raw result before running the full suite.

The `diagnostic-full-v1`, `diagnostic-4k-v1`, and `diagnostic-large-diff-v1` profiles are for investigation. A setting override that changes a named profile is recorded as `diagnostic-custom-v1`. Diagnostic runs do not enter the leaderboards.

Every profile runs lgtmaybe unfiltered: `--min-confidence 0 --keep-broad-findings`. Newer lgtmaybe releases drop low-confidence and broad findings by default, which would hide part of what each lens reports. Pinning both keeps the leaderboard measuring each lens's own output, and comparable with runs on earlier releases. A release that does not list one of these options gets no flag, and the run records that setting as `unsupported`. To measure the filters, add `--min-confidence 5` or `--drop-broad-findings` to a run; that makes it a diagnostic run. A release that lacks the option stops the run before any model call.

To compare review options, run a baseline and a variant with the same lgtmaybe version, model, and cases, changing one of `--preset`, `--reflect`, `--recursive`, `--static-analysis`, `--mid-review-retrieval`, `--feature-completeness`, `--min-confidence`, `--drop-broad-findings`, or `--triage-model` at a time. `--suite review-options` provides small cross-file retrieval and triage probes. Then use `uv run bench compare --baseline results/raw/<baseline>.json --variant results/raw/<variant>.json`. The comparison checks pairing and reports recall, false positives, completeness, tokens, time, and cost when the raw runs contain it. These diagnostics never enter either leaderboard.

## Results

Each table shows the ten highest-scoring complete canonical runs for its suite, across lgtmaybe versions. The `lgtmaybe` column identifies the version used. Scores from different suites are not comparable.

<!-- BENCH_RESULTS_START -->
## Validated breadth — top 10

Complete `breadth-validated` runs using `canonical-breadth`, ranked by median score across lgtmaybe versions. Where measured, the score is balanced F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Successful reflection and other non-finding stages are excluded. Scores are not comparable with long horizon. The first row is the leader.

| date | provider | model | lgtmaybe | score | completeness | balanced recall | precision | false positives | clean pass | adjudication | audit | settings |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 2026-12-02 | bedrock | us.anthropic.claude-sonnet-5-5 | lgtmaybe 3.1.3 | 90.8% provisional | 100.0% | 91.4% | 91.4% | 6 | 77.8% | 97.3% | no | — |
| 2026-12-12 | openrouter | anthropic/claude-fable-5.2 | lgtmaybe 3.1.7 | 89.2% provisional | 99.3% | 92.9% | 89.2% | 8 | 77.8% | 98.6% | no | — |
| 2026-12-12 | openrouter | anthropic/claude-opus-4.7 | lgtmaybe 3.1.7 | 89.1% provisional | 100.0% | 90.0% | 88.9% | 8 | 77.8% | 97.3% | no | — |
| 2026-12-02 | bedrock | us.anthropic.claude-opus-5-5 | lgtmaybe 3.1.3 | 85.9% provisional | 100.0% | 91.4% | 84.6% | 12 | 66.7% | 97.5% | no | — |
| 2026-12-12 | openrouter | anthropic/claude-opus-4.8 | lgtmaybe 3.1.7 | 84.2% provisional | 100.0% | 90.0% | 83.1% | 13 | 77.8% | 97.5% | no | — |
| 2026-12-12 | openrouter | anthropic/claude-opus-4.6 | lgtmaybe 3.1.7 | 83.5% provisional | 100.0% | 74.3% | 84.8% | 10 | 66.7% | 98.4% | no | — |
| 2026-12-12 | openrouter | anthropic/claude-opus-5 | lgtmaybe 3.1.7 | 83.3% provisional | 100.0% | 88.6% | 82.1% | 14 | 55.6% | 97.5% | no | — |
| 2026-12-07 | openrouter | ~google/gemini-neon-latest | lgtmaybe 3.1.4 | 82.2% provisional | 100.0% | 85.7% | 81.3% | 14 | 77.8% | 98.7% | no | — |
| 2026-12-12 | openrouter | z-ai/glm-5.4 | lgtmaybe 3.1.7 | 81.2% provisional | 99.3% | 78.6% | 82.6% | 12 | 66.7% | 98.6% | no | — |
| 2026-12-12 | openrouter | anthropic/claude-sonnet-5 | lgtmaybe 3.1.7 | 80.9% provisional | 100.0% | 81.4% | 80.8% | 14 | 77.8% | 97.5% | no | — |

## Historical breadth — top 10

Complete `breadth` runs using `canonical-breadth`, ranked by median score across lgtmaybe versions. Where measured, the score is balanced F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Successful reflection and other non-finding stages are excluded. Historical scores were recalculated from unchanged raw evidence. Scores are not comparable with long horizon. Historical breadth cases contain unvalidated targets; their ranking is archival.

| date | provider | model | lgtmaybe | score | completeness | balanced recall | precision | false positives | clean pass | adjudication | audit | settings |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 2026-08-17 | openrouter | qwen/qwen3.8-max | lgtmaybe 2.2.0 | 78.9% provisional | 100.0% | 61.4% | 84.9% | 8 | 77.8% | 98.1% | no | — |
| 2026-09-24 | openrouter | google/gemini-3.8-flash | lgtmaybe 2.8.5 | 75.4% | 100.0% | 62.9% | 79.3% | 12 | 22.2% | 100.0% | no | — |
| 2026-08-16 | openrouter | openai/gpt-5.6-sol | lgtmaybe 2.1.4 | 69.3% provisional | 100.0% | 58.6% | 72.1% | 17 | 33.3% | 98.4% | no | — |
| 2026-09-24 | openrouter | x-ai/grok-4.7 | lgtmaybe 2.8.5 | 68.9% provisional | 100.0% | 62.9% | 70.1% | 20 | 11.1% | 98.5% | no | — |
| 2026-08-17 | openrouter | google/gemini-3.7-flash | lgtmaybe 2.2.0 | 68.7% | 100.0% | 54.3% | 72.7% | 15 | 44.4% | 100.0% | no | — |
| 2026-09-24 | openrouter | z-ai/glm-5.3-flash | lgtmaybe 2.8.5 | 68.2% provisional | 99.3% | 62.9% | 70.0% | 21 | 11.1% | 98.5% | no | — |
| 2026-08-16 | openrouter | google/gemini-3.7-flash | lgtmaybe 2.1.4 | 67.9% provisional | 97.8% | 48.6% | 77.8% | 10 | 55.6% | 100.0% | no | — |
| 2026-08-18 | openrouter | z-ai/glm-5.2 | lgtmaybe 2.2.0 | 66.0% provisional | 93.3% | 72.9% | 69.6% | 24 | 11.1% | 98.8% | no | — |
| 2026-09-24 | openrouter | moonshotai/kimi-k3 | lgtmaybe 2.8.5 | 64.3% provisional | 100.0% | 65.7% | 63.3% | 27 | 0.0% | 98.6% | no | — |
| 2026-08-18 | openrouter | minimax/minimax-m3 | lgtmaybe 2.2.0 | 64.2% provisional | 97.8% | 58.6% | 67.7% | 20 | 33.3% | 98.4% | no | — |

## Validated long horizon — top 10

Complete `long-horizon-validated` runs using `canonical-long-horizon`, ranked by median score across lgtmaybe versions. Scores show the median across repeats; `(1 run)` marks a run recorded before the profile moved to three repeats, which is noisier. Recall covers 32 planted bugs in four cases; a fifth case is clean. Where measured, the score is F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Scores are not comparable with breadth.

### Model summary

| date | provider | model | lgtmaybe | score | completeness | recall | precision | true positives | false positives |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 2026-12-12 | openrouter | anthropic/claude-sonnet-4.6 | lgtmaybe 3.1.7 | 84.7% | 100.0% | 65.6% | 91.3% | 21 | 2 |
| 2026-12-12 | openrouter | anthropic/claude-opus-4.6 | lgtmaybe 3.1.7 | 76.9% | 100.0% | 75.0% | 77.4% | 24 | 7 |
| 2026-12-02 | bedrock | us.anthropic.claude-sonnet-5-5 | lgtmaybe 3.1.3 | 76.7% (1 run) | 100.0% | 84.4% | 75.0% | 27 | 9 |
| 2026-12-07 | openrouter | anthropic/claude-haiku-5.5 | lgtmaybe 3.1.4 | 74.3% (1 run) | 100.0% | 68.8% | 75.9% | 22 | 7 |
| 2026-12-12 | openrouter | anthropic/claude-opus-4.8 | lgtmaybe 3.1.7 | 73.9% | 100.0% | 81.2% | 71.8% | 26 | 11 |
| 2026-12-07 | openrouter | ~google/gemini-neon-latest | lgtmaybe 3.1.4 | 70.5% | 100.0% | 96.9% | 66.0% | 31 | 16 |
| 2026-12-07 | openrouter | anthropic/claude-haiku-5.5 | lgtmaybe 3.1.4 | 69.4% | 100.0% | 68.8% | 67.6% | 22 | 12 |
| 2026-12-12 | openrouter | anthropic/claude-opus-4.7 | lgtmaybe 3.1.7 | 69.1% | 100.0% | 81.2% | 66.7% | 26 | 13 |
| 2026-12-12 | openrouter | anthropic/claude-sonnet-5 | lgtmaybe 3.1.7 | 68.6% | 100.0% | 87.5% | 65.1% | 28 | 15 |
| 2026-12-13 | openrouter | google/gemma-4-26b-a4b-it | lgtmaybe 3.1.8 | 67.3% | 100.0% | 46.9% | 77.8% | 15 | 4 |

## Historical long horizon — top 10

Complete `long-horizon` runs using `canonical-long-horizon`, ranked by median score across lgtmaybe versions. Scores show the median across repeats; `(1 run)` marks a run recorded before the profile moved to three repeats, which is noisier. Recall covers 32 planted bugs in four cases; a fifth case is clean. Where measured, the score is F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Historical scores were recalculated from unchanged raw evidence. Scores are not comparable with breadth. Historical cases include unplanted threshold changes; their ranking is archival.

### Model summary

| date | provider | model | lgtmaybe | score | completeness | recall | precision | true positives | false positives |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| 2026-09-24 | openrouter | google/gemini-3.8-flash | lgtmaybe 2.8.5 | 77.8% (1 run) | 100.0% | 87.5% | 75.7% | 28 | 9 |
| 2026-08-18 | openrouter | qwen/qwen3.8-max | lgtmaybe 2.2.0 | 76.9% (1 run) | 100.0% | 75.0% | 77.4% | 24 | 7 |
| 2026-09-24 | openrouter | openai/gpt-6-luna | lgtmaybe 2.8.5 | 71.8% (1 run) | 100.0% | 84.4% | 69.2% | 27 | 12 |
| 2026-08-15 | openrouter | google/gemini-3.7-flash | lgtmaybe 2.1.4 | 70.5% (1 run) | 93.3% | 81.2% | 74.3% | 26 | 9 |
| 2026-08-15 | openrouter | kwaipilot/kat-coder-pro-v2.5 | lgtmaybe 2.1.4 | 68.9% (1 run) | 97.8% | 68.8% | 71.0% | 22 | 9 |
| 2026-08-15 | openrouter | x-ai/grok-4.6 | lgtmaybe 2.1.4 | 59.2% (1 run) | 100.0% | 84.4% | 55.1% | 27 | 22 |
| 2026-08-15 | openrouter | anthropic/claude-sonnet-5 | lgtmaybe 2.1.4 | 57.7% (1 run) | 100.0% | 56.2% | 58.1% | 18 | 13 |
| 2026-08-15 | openrouter | deepseek/deepseek-v4-pro-0813 | lgtmaybe 2.1.4 | 57.6% (1 run) | 84.4% | 37.5% | 85.7% | 12 | 2 |
| 2026-09-24 | openrouter | qwen/qwen3.8-flash | lgtmaybe 2.8.5 | 57.2% (1 run) | 93.3% | 78.1% | 58.1% | 25 | 18 |
| 2026-08-15 | openrouter | kwaipilot/kat-coder-air-v2.5 | lgtmaybe 2.1.4 | 56.9% (1 run) | 91.1% | 62.5% | 62.5% | 20 | 12 |
<!-- BENCH_RESULTS_END -->

## Further results

- [RESULTS.md](RESULTS.md) has every stored completed run and per-case detail.
- [dashboard/index.html](dashboard/index.html) offers sorting and filters for runs, languages, and review lenses.

Focused and diagnostic runs appear in both, but not in the leaderboards.

Each run checkpoints a JSON result under `results/raw/`. It retains final findings (including false positives), evidence IDs, token and truncation data, and the resolved profile. The status is `in_progress` until all cases and repeats finish, then `complete`. A full-corpus canonical run stops at its first failed observation and becomes `ineligible`; its result records where and why it stopped. Focused and diagnostic runs continue collecting failures for investigation.

Compatible lgtmaybe versions also write immutable gzip audit traces under `results/audit/`, showing candidates and later filtering decisions. Human classifications are append-only events under `results/adjudications/`; corrections supersede earlier classifications without changing raw output.

`uv run bench report` reapplies adjudications, recalculates scores, and regenerates the marked README results, `RESULTS.md`, and `dashboard/`. API endpoints are redacted; provider credentials are not stored.

## How the score is calculated

1. Each case has a clean Git revision and a changed revision. The runner asks lgtmaybe to review their diff.
2. A finding catches a planted bug when the file matches, its line is within three lines, an expected keyword appears in the title or body, and it meets any minimum severity. Each bug can be caught once.
3. Every other finding is a false positive, including plausible issues not listed in the corpus. `precision = true positives / (true positives + false positives)`.
4. Both suites use F0.5: `score = 1.25 × precision × recall / (0.25 × precision + recall)`, or 0% when the denominator is zero. It weights precision twice as heavily as recall. Long horizon uses recall over planted bugs; breadth uses balanced recall across language and lens combinations. Where call data is available, the score is also scaled by completeness: the share of review lenses that returned parseable findings. lgtmaybe retries a truncated call at lower effort or splits its batch, so a lens counts as complete when any of its calls returned findings. Call completeness, the share of individual calls that returned findings, is reported separately with truncations and time and does not affect the score.
5. Each repeat is scored separately. Tables show the median and, when repeats differ, the minimum–maximum range.

Score change, 2026-12-07: completeness changed from counting review calls to counting review lenses. A truncated first attempt that lgtmaybe recovered had been counted as a failure, which cut the scores of models that loop even when no findings were lost. Every published score was recalculated from unchanged raw results, so earlier quoted scores are not comparable with the current tables.

Long horizon has 32 planted bugs across four cases; findings on its fifth, clean case are false positives. Breadth averages recall across 70 primary language and lens combinations, giving each equal weight. Both suites use three repeats and rank by the median; long-horizon runs recorded before 2026-12-07 have one repeat and are marked `(1 run)`. A breadth run with unresolved findings is marked provisional until classified.

For a closer comparison, use the dashboard to filter to one lgtmaybe version. It also shows timing, tokens, truncations, and settings.

## Contributing cases

Each `corpus/<name>/` case contains `base/`, `changed/`, and `case.json`. Planted bugs must be visible in the diff. Claims requiring unseen context belong in `forbidden`. Once a raw result references a case, keep it unchanged and add a versioned replacement such as `<name>-v2`.
