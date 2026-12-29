# lgtmaybe-bench

Repeatable benchmarks for [lgtmaybe](https://github.com/MattJColes/lgtmaybe), measuring findings, false positives, token use, truncation, and run time.

## The two benchmarks

The two benchmarks measure different properties. Compare models within a suite, not across suites.

| suite | question | corpus |
|---|---|---|
| `breadth-validated-v3.3` | Can the reviewer distinguish a missed requirement from a deliberate scope decision? | The 93 v3.2 cases plus four issue snapshots. 97 cases, 291 reviews over three repeats. |
| `breadth-validated-v3.1` | Can a review spot weak assertions and missing coverage across languages? | The 53 v3 cases plus 13 pairs of gaps and correct controls. 79 cases, 237 reviews over three repeats. |
| `long-horizon-validated-v4.1` | Can the reviewer find implementation bugs and test gaps in the same large PR? | Four sizes with eight independent implementation bugs and two test gaps each, plus one clean PR. |
| `long-horizon-validated-v4` | Can a model handle a large, realistic pull request? | Five Python pull requests of about 750 to 4,800 changed lines, with their own tests. Four plant eight bugs each; the fifth is clean. [Original v4 methodology](#the-large-pull-request-suite). |
| `long-horizon-validated-v3` | Does recall hold up as the diff grows? | Replaced by v4 for new runs; its results stay below. Five Python cases of 4 to 43 modules whose diffs change about 540 to 2,270 lines. Four plant the same eight bugs; the fifth is clean. Each bug only shows when two functions are read together, a producer and a consumer in different modules about half the diff apart, so the distance grows with the diff. Which bug sits where rotates with size. Each case also adds four decoys that look wrong but are correct. A finding anywhere in either function counts, and a repeat finding on a caught bug is neutral. |
| `breadth-validated-v3` | Does the review catch different kinds of issues across languages? | 53 runnable changes across seven programming languages, GitHub Actions, and Terraform: 83 independent language/lens targets and 17 clean changes. Each language's security, correctness, tests, performance, documentation, intent and architecture targets need reasoning across functions or files: an export that skips its sibling's owner check, a cache key missing a parameter, a lookup hidden behind a helper in another file, a retry count that changes behaviour. Every new case also carries decoys, code that looks wrong but is correct, so flagging it costs precision. Dart has no feature-completeness target because lgtmaybe cannot parse Dart, so its feature-completeness case is clean. |

The README and `RESULTS.md` report only runs made with lgtmaybe 4.0 or later. lgtmaybe 4.0 restored the architecture lens to the `fast` preset and added the feature-completeness lens, so earlier scores measure a different review. Older runs and suites stay in `results/raw/` and the dashboard.

Each suite has its own leaderboard below.

### Issue snapshots in breadth v3.3

The four new cases share one delivery fee patch and commit message. Only the issue
changes. The patch misses an inclusive threshold. It meets an exclusive threshold,
leaves a follow-up for later and uses an alternative to the suggested helper in
the three clean controls.

These synthetic snapshots are stored as unchanged OpenSpec files for the spec lens.
This exercises interpretation of the evidence. It cannot measure GitHub issue
retrieval or the improvement from enabling it. Use lgtmaybe 4.9.0 or newer for
the inherited v3.2 cases. Check the prompts locally with
`uv run python scripts/check_review_batches.py breadth-validated-v3.3`.

### What the coverage cases measure

Both new suites need lgtmaybe 4.2.0 or later. Use `ast-grep` on the reviewer's PATH for related-test discovery. Check that the installed reviewer sees the evidence before spending money on a run.

- **Spec assertions.** In all seven languages, the implementation renews membership for exactly 30 days. One test accepts any later date, so a 28-day renewal passes. The control checks the exact date.
- **Unchanged tests.** In six languages the same shipping change appears twice. Only the tests outside the diff differ. One suite misses the lower threshold for premium members. The control exercises the boundary. Dart has no related-test parser.
- **Large PRs.** Billing, bookings, supplier imports and document sharing each include a weak assertion and an uncovered branch. The webhook PR has correct coverage. The four diffs change about 750, 1,600, 2,500 and 4,800 lines.

The v4.1 pass mark is a median of **at least six of eight implementation bugs at every size**. A model finding five bugs and both gaps at one size fails. Passing runs rank by median test gaps caught across the four sizes (out of eight), then fewer false positives and lower estimated cost per 1,000 changed lines. The combined score remains available for diagnosis. Compare results only within the same suite version.

Run the real reviewer against a local stand-in endpoint to check the 26 new breadth cases and all five large PRs. The checks require the full test or spec alongside its changed file and verify that each planted bug's spans fit together in one prompt.

```sh
uv run python scripts/check_review_batches.py breadth-validated-v3.1
uv run python scripts/check_review_batches.py long-horizon-validated-v4.1
```

Keep trials outside the leaderboards with `bench run --output DIR`. Inspect unmatched findings before publishing a new suite. Published cases stay fixed.

### The large pull request suite

On `long-horizon-validated-v3`, recall does not fall as diffs grow, and the strongest models find every bug. Ranking those models more finely would say little, so `long-horizon-validated-v4` asks a simpler question: can a model handle a large, realistic pull request? A model passes when it finds at least 6 of the 8 planted bugs at every size. Among models that pass, compare false positives and cost.

The suite has four Python cases with planted bugs, of about 750, 1,600, 2,500 and 4,800 changed lines, and a clean one of about 1,600. Each is written as one plausible pull request, with its own tests, rather than generated from a template. Each bug depends on at least three places in the diff. The four cases plant the same eight kinds of bug, such as a unit mismatch or a stale cache, but all 32 are separate bugs with their own cause. Every case has decoys that look wrong but are correct.

v4 scores are never ranked with v3 scores. Before any result was published, the findings of a full trial run were reviewed to check the cases and scoring. `bench run --output DIR` keeps such a run outside `results/raw/` and the reports.

`uv run python scripts/check_review_batches.py long-horizon-validated-v4` runs the installed `lgtmaybe` against a local stand-in endpoint and confirms that one prompt shows every place of each bug. It costs nothing. After editing an original v4 case, run `uv run python scripts/write_long_horizon_v4.py` to update its line numbers.

## Running the benchmark

Install dependencies and run one canonical long-horizon benchmark:

```sh
uv sync --python 3.12
uv run bench run --provider openrouter --model google/gemini-3.8-flash --suite long-horizon-validated-v4.1 --profile canonical-long-horizon
uv run bench report
```

`canonical-long-horizon` uses lgtmaybe's full preset, three repeats per case, a 100,000-token input cap, and no output-token cap. The v4.1 leaderboard ranks passing runs by test gaps, false positives and cost. A new run uses the latest stable lgtmaybe release.

To run the breadth suite (`breadth-validated-v3.1` is the default for `bench run`):

```sh
uv run bench run --provider openrouter --model google/gemini-3.8-flash --suite breadth-validated-v3.1 --profile canonical-breadth
```

`breadth-validated-v3` needs lgtmaybe 4.0 or later for the feature-completeness lens. On an older release the run stops before any model call, so no cell is scored as missed.

A feature-completeness case adds a member to a set, such as an enum value, and leaves one unchanged file that lists the other members without it. That file is the target. Each case also has a trap: a listing whose default branch is already right for the new member.

`canonical-breadth` uses the fast preset, three repeats, a 16,384-token output cap per provider call, and explicit `low` reasoning effort. The output cap and 100,000-token input cap limit oversized calls. A call that hits a cap is recorded as truncation evidence. Setting reasoning effort explicitly avoids provider defaults that can consume the context before the model returns parseable findings.

Each run uses `uv` to fetch and cache the latest stable lgtmaybe release. Set the provider's usual credentials in your environment; they are not written to raw results. For example, in PowerShell:

```powershell
$env:OPENAI_API_KEY = "..."
uv run bench run --provider openai --model gpt-5.5 --suite long-horizon-validated-v4.1 --profile canonical-long-horizon
```

Full runs can cost provider money and take hours. To try one case first, add `--case <case-name> --repeats 1`, then inspect its raw result before running the full suite.

The `diagnostic-full-v1`, `diagnostic-4k-v1`, and `diagnostic-large-diff-v1` profiles are for investigation. A setting override that changes a named profile is recorded as `diagnostic-custom-v1`. Diagnostic runs do not enter the leaderboards.

Every profile runs lgtmaybe unfiltered: `--min-confidence 0 --keep-broad-findings`. Newer lgtmaybe releases drop low-confidence and broad findings by default, which would hide part of what each lens reports. Pinning both keeps the leaderboard measuring each lens's own output, and comparable with runs on earlier releases. A release that does not list one of these options gets no flag, and the run records that setting as `unsupported`. To measure the filters, add `--min-confidence 5` or `--drop-broad-findings` to a run; that makes it a diagnostic run. A release that lacks the option stops the run before any model call.

To measure the filters without a second run, replay them on a stored unfiltered run:

```bash
uv run bench replay-filters --run results/raw/<run>.json
```

Every stored finding records the `confidence` and `broad` values both filters read, so the replay drops what lgtmaybe would drop, with no model call. It applies `--min-confidence 5` and drops broad findings outside intent, spec and feature completeness, as lgtmaybe does by default. `--min-confidence 0` or `--keep-broad-findings` turns one filter off, so you can measure the other alone. It prints JSON: recall, precision, false positives, clean pass rate and per-lens recall, unfiltered and filtered, scored as the leaderboard scores them. It also counts each dropped finding by filter, category and how the scorer classed it. One gap: lgtmaybe applies the confidence floor before it settles opposing advice, so in an unfiltered run a low-confidence finding can remove a nearby ponytail finding that a filtered run would keep. The replay cannot restore it, so filtered ponytail counts can read slightly low. It refuses a run that was already filtered or did not complete, and writes nothing.

Add `--pooled` to `replay-filters` to count individual targets on strict suites. Each view shows the existing `score` and `completeness` alongside a `pooled` object with `tp`, `fp`, `fn` and `f2`. Within each repeat we count each planted issue once and compute `5 TP / (5 TP + 4 FN + FP)`. Each field shows its own median across repeats. The diagnostic leaves out the completeness adjustment. The leaderboard still uses F0.5. Replay only simulates the two stored filters and cannot reproduce extra verification calls.

To compare review options, run a baseline and a variant with the same lgtmaybe version, model, and cases, changing one of `--preset`, `--reflect`, `--recursive`, `--static-analysis`, `--mid-review-retrieval`, `--feature-completeness`, `--min-confidence`, `--drop-broad-findings`, or `--triage-model` at a time. `--suite review-options` provides small cross-file retrieval and triage probes. Then use `uv run bench compare --baseline results/raw/<baseline>.json --variant results/raw/<variant>.json`. The comparison checks pairing and reports recall, false positives, completeness, tokens, time, and cost when the raw runs contain it. These diagnostics never enter either leaderboard.

## Results

Each table shows the ten highest-ranked complete canonical runs for its suite on lgtmaybe 4.x. The `lgtmaybe` column identifies the version used. Scores from different suites are not comparable.

<!-- BENCH_RESULTS_START -->
## Validated breadth with test coverage — top 10

Complete `breadth-validated-v3.1` runs using `canonical-breadth`, ranked by median score across lgtmaybe versions. Where measured, the score is balanced F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Successful reflection and other non-finding stages are excluded. Scores are not comparable with long horizon. The first row is the leader.

| date | provider | model | lgtmaybe | score | est. cost / small PR | completeness | balanced recall | precision | false positives | clean pass | adjudication | audit | settings |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 2026-12-20 | openrouter | anthropic/claude-sonnet-5.5 | lgtmaybe 4.8.1 | 77.1% | $0.10 (best value) | 100.0% | 80.7% | 75.2% | 27 | 63.3% | 100.0% | yes | — |
| 2026-12-23 | openai-compatible | Muse Glimmer 1.5 30B NVFP4 | lgtmaybe 4.12.0 | 72.5% | $0.011 (best value) | 100.0% | 80.1% | 70.8% | 33 | 63.3% | 100.0% | yes | api base http://127.0.0.1:8000/v1; concurrency 8 |
| 2026-12-22 | openrouter | anthropic/claude-sonnet-5.6 | lgtmaybe 4.9.1 | 69.7% | $0.12 | 100.0% | 94.6% | 65.3% | 50 | 30.0% | 100.0% | yes | — |
| 2026-12-24 | openrouter | deepseek/deepseek-v4.1-flash-1214 | lgtmaybe 4.12.0 | 68.8% | $0.0015 (best value) | 99.3% | 90.4% | 65.2% | 48 | 43.3% | 100.0% | partial | — |
| 2026-12-20 | openrouter | anthropic/claude-haiku-5.5 | lgtmaybe 4.8.1 | 68.3% | $0.0063 | 100.0% | 75.9% | 66.7% | 38 | 46.7% | 100.0% | yes | — |
| 2026-12-23 | openai-compatible | ukisai/Swift-Qwen4-35B-A3B | lgtmaybe 4.12.0 | 67.5% | $0.0015 | 100.0% | 83.7% | 64.3% | 46 | 43.3% | 100.0% | yes | api base http://127.0.0.1:8000/v1; concurrency 8 |
| 2026-12-20 | openrouter | deepseek/deepseek-v4.1-flash-1214 | lgtmaybe 4.8.1 | 67.2% | $0.0052 | 100.0% | 89.2% | 63.3% | 51 | 43.3% | 100.0% | yes | — |
| 2026-12-20 | openrouter | openai/gpt-6-luna | lgtmaybe 4.8.1 | 63.1% | $0.0035 | 100.0% | 63.3% | 63.1% | 37 | 70.0% | 100.0% | yes | — |
| 2026-12-20 | openai-compatible | ukisai/Swift-Qwen4-35B-A3B | lgtmaybe 4.8.1 | 62.9% | $0.0013 (best value) | 100.0% | 80.7% | 59.6% | 55 | 40.0% | 100.0% | yes | api base http://localhost:8000/v1; concurrency 8 |
| 2026-12-28 | openai-compatible | ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF-MXFP4 | lgtmaybe 4.12.0 | 51.4% | $0.0034 | 97.8% | 73.5% | 48.0% | 78 | 43.3% | 100.0% | partial | api base http://localhost:8080/v1; concurrency 8 |

Costs are estimates from OpenRouter list prices recorded on 2026-12-15, 2026-12-19, 2026-12-20, 2026-12-22, 2026-12-24. `best value` marks a run that no other run here beats on both score and cost. `Muse Glimmer 1.5 30B NVFP4` is priced as `meta/muse-glimmer-1.5`. `ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF-MXFP4` is priced as `mistralai/mistral-5-nano`. `ukisai/Swift-Qwen4-35B-A3B` is priced as `qwen/qwen4-35b-a3b`.

## Validated breadth with harder targets and decoys — top 10

Complete `breadth-validated-v3` runs using `canonical-breadth`, ranked by median score across lgtmaybe versions. Where measured, the score is balanced F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Successful reflection and other non-finding stages are excluded. Scores are not comparable with long horizon. The first row is the leader.

| date | provider | model | lgtmaybe | score | est. cost / small PR | completeness | balanced recall | precision | false positives | clean pass | adjudication | audit | settings |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 2026-12-15 | openrouter | google/gemini-4-neon | lgtmaybe 4.1.0 | 81.2% | $0.20 (best value) | 100.0% | 96.4% | 78.1% | 23 | 76.5% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-sonnet-5.5 | lgtmaybe 4.1.0 | 78.7% | $0.11 (best value) | 100.0% | 72.3% | 80.5% | 15 | 70.6% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-opus-4.8 | lgtmaybe 4.1.0 | 78.4% | $0.27 | 100.0% | 75.9% | 78.3% | 18 | 82.4% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-sonnet-5.5 | lgtmaybe 4.1.1 | 77.0% | $0.11 | 100.0% | 78.3% | 76.4% | 21 | 70.6% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-fable-5.2 | lgtmaybe 4.1.0 | 76.8% | $0.46 | 99.6% | 85.5% | 75.2% | 25 | 88.2% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-opus-5.5 | lgtmaybe 4.1.0 | 76.5% | $0.21 | 100.0% | 83.1% | 74.3% | 25 | 52.9% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-sonnet-4.6 | lgtmaybe 4.1.0 | 75.2% | $0.13 | 100.0% | 71.1% | 76.2% | 19 | 41.2% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-opus-5.5 | lgtmaybe 4.1.1 | 74.8% | $0.21 | 100.0% | 94.0% | 71.6% | 31 | 52.9% | 100.0% | no | — |
| 2026-12-15 | openrouter | anthropic/claude-opus-4.6 | lgtmaybe 4.1.0 | 74.1% | $0.20 | 100.0% | 66.3% | 77.0% | 17 | 76.5% | 100.0% | no | — |
| 2026-12-15 | openrouter | z-ai/glm-5.4 | lgtmaybe 4.1.1 | 72.8% | $0.042 (best value) | 100.0% | 77.1% | 71.7% | 26 | 70.6% | 100.0% | no | — |

Costs are estimates from OpenRouter list prices recorded on 2026-12-15. `best value` marks a run that no other run here beats on both score and cost.

## Validated long horizon with test coverage — top 10

Complete `long-horizon-validated-v4.1` runs using `canonical-long-horizon`, ranked first by passing, then among passing runs by more test gaps caught, fewer false positives and lower cost. Scores show the median across repeats; `(1 run)` marks a run recorded before the profile moved to three repeats, which is noisier. Recall covers 32 implementation bugs and eight test gaps across four cases; a fifth case is clean. Where measured, the score is F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Scores are not comparable with breadth. Passing requires at least six of eight implementation bugs at each size by median count. Test gaps never count toward this threshold.

### Model summary

| date | provider | model | lgtmaybe | score | handles large PRs | test gaps caught | est. cost / 1k lines | completeness | recall | precision | true positives | false positives |
|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-20 | openrouter | anthropic/claude-sonnet-5.5 | lgtmaybe 4.8.1 | 90.1% | yes | 8/8 | $0.75 (best value) | 100.0% | 85.0% | 91.9% | 34 | 3 |
| 2026-12-22 | openrouter | anthropic/claude-sonnet-5.6 | lgtmaybe 4.9.1 | 57.9% | yes | 8/8 | $0.86 | 100.0% | 90.0% | 52.8% | 36 | 34 |
| 2026-12-23 | openai-compatible | Muse Glimmer 1.5 30B NVFP4 | lgtmaybe 4.12.0 | 72.4% | no | 8/8 | $0.16 (best value) | 100.0% | 82.5% | 70.2% | 33 | 14 |
| 2026-12-20 | openrouter | anthropic/claude-haiku-5.5 | lgtmaybe 4.8.1 | 71.8% | no | 8/8 | $0.046 (best value) | 100.0% | 67.5% | 73.0% | 27 | 10 |
| 2026-12-23 | openai-compatible | ukisai/Swift-Qwen4-35B-A3B | lgtmaybe 4.12.0 | 69.4% | no | 7/8 | $0.012 (best value) | 100.0% | 70.0% | 68.2% | 28 | 14 |
| 2026-12-20 | openai-compatible | ukisai/Swift-Qwen4-35B-A3B | lgtmaybe 4.8.1 | 66.0% | no | 8/8 | $0.013 | 100.0% | 67.5% | 65.1% | 27 | 15 |
| 2026-12-20 | openrouter | deepseek/deepseek-v4.1-flash-1214 | lgtmaybe 4.8.1 | 59.8% | no | 8/8 | $0.065 | 100.0% | 82.5% | 55.9% | 33 | 26 |
| 2026-12-20 | openrouter | openai/gpt-6-luna | lgtmaybe 4.8.1 | 56.5% | no | 8/8 | $0.030 | 100.0% | 70.0% | 53.8% | 28 | 24 |
| 2026-12-22 | openai-compatible | mistral-5-flash | lgtmaybe 4.10.0 | 40.4% | no | 7/8 | $0.055 | 78.2% | 55.0% | 48.9% | 22 | 23 |
| 2026-12-24 | openrouter | deepseek/deepseek-v4.1-flash-1214 | lgtmaybe 4.12.0 | 27.1% | no | 8/8 | $0.018 | 94.5% | 77.5% | 24.2% | 31 | 97 |

Costs are estimates from OpenRouter list prices recorded on 2026-12-15, 2026-12-19, 2026-12-20, 2026-12-22, 2026-12-24. `best value` marks a run that no other run here beats on both score and cost. `Muse Glimmer 1.5 30B NVFP4` is priced as `meta/muse-glimmer-1.5`. `mistral-5-flash` is priced as `mistralai/mistral-5-flash`. `ukisai/Swift-Qwen4-35B-A3B` is priced as `qwen/qwen4-35b-a3b`.

## Validated long horizon with cross-file bugs — top 10

Complete `long-horizon-validated-v3` runs using `canonical-long-horizon`, ranked by median score across lgtmaybe versions. Scores show the median across repeats; `(1 run)` marks a run recorded before the profile moved to three repeats, which is noisier. Recall covers 32 planted bugs in four cases; a fifth case is clean. Where measured, the score is F0.5 multiplied by `completeness`, the share of review lenses that returned parseable findings after lgtmaybe's retries. Scores are not comparable with breadth.

### Model summary

| date | provider | model | lgtmaybe | score | est. cost / 1k lines | completeness | recall | precision | true positives | false positives |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-15 | openrouter | google/gemini-4-neon | lgtmaybe 4.1.0 | 100.0% | $2.94 (best value) | 100.0% | 100.0% | 100.0% | 32 | 0 |
| 2026-12-15 | openrouter | google/gemini-4-carbon | lgtmaybe 4.1.0 | 100.0% | $3.17 | 100.0% | 100.0% | 100.0% | 32 | 0 |
| 2026-12-15 | openrouter | meta/muse-ember | lgtmaybe 4.1.0 | 98.0% | $0.086 (best value) | 100.0% | 100.0% | 100.0% | 32 | 0 |
| 2026-12-19 | openai-compatible | meta-models/Muse-Glimmer-1.5-30B-NVFP4 | lgtmaybe 4.1.1 | 96.9% | $0.21 | 100.0% | 96.9% | 96.9% | 31 | 1 |
| 2026-12-15 | openrouter | anthropic/claude-fable-5.2 | lgtmaybe 4.1.0 | 95.2% | $6.85 | 100.0% | 100.0% | 94.1% | 32 | 2 |
| 2026-12-15 | openrouter | anthropic/claude-sonnet-5.5 | lgtmaybe 4.1.0 | 93.8% | $1.47 | 100.0% | 93.8% | 93.8% | 30 | 2 |
| 2026-12-15 | openrouter | anthropic/claude-opus-5.5 | lgtmaybe 4.1.0 | 92.3% | $2.90 | 100.0% | 100.0% | 91.2% | 32 | 3 |
| 2026-12-15 | openrouter | moonshotai/kimi-k3.1-pro | lgtmaybe 4.1.0 | 88.9% | $0.77 | 100.0% | 100.0% | 86.5% | 32 | 5 |
| 2026-12-15 | openrouter | anthropic/claude-haiku-5.5 | lgtmaybe 4.1.0 | 88.8% | $0.077 (best value) | 100.0% | 84.4% | 90.0% | 27 | 3 |
| 2026-12-15 | openrouter | z-ai/glm-5.4 | lgtmaybe 4.1.0 | 87.5% | $1.38 | 100.0% | 90.6% | 87.5% | 29 | 4 |

Costs are estimates from OpenRouter list prices recorded on 2026-12-15, 2026-12-19. `best value` marks a run that no other run here beats on both score and cost. `meta-models/Muse-Glimmer-1.5-30B-NVFP4` is priced as `meta/muse-glimmer-1.5`.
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
2. A finding catches a planted bug when it is near the bug, an expected keyword appears in the title or body, and it meets any minimum severity. Near means in the same file and within three lines of the bug or of an alternate line listed for it, or anywhere inside a function span listed for it, which may be in another file. Each bug can be caught once.
3. Every other finding is a false positive, including plausible issues not listed in the corpus. The exception is in `long-horizon-validated-v3`, `long-horizon-validated-v4`, `long-horizon-validated-v4.1`, `breadth-validated-v3`, `breadth-validated-v3.1`, `breadth-validated-v3.2` and `breadth-validated-v3.3`: a second finding on a bug that was already caught is a duplicate and counts in neither term. `long-horizon-validated-v3` also leaves out findings that name an import cycle its generator created by accident. `precision = true positives / (true positives + false positives)`.
4. Both suites use F0.5: `score = 1.25 × precision × recall / (0.25 × precision + recall)`, or 0% when the denominator is zero. It weights precision twice as heavily as recall. Long horizon uses recall over planted bugs; breadth uses balanced recall across language and lens combinations. Where call data is available, the score is also scaled by completeness: the share of review lenses that returned parseable findings. lgtmaybe retries a truncated call at lower effort or splits its batch, so a lens counts as complete when any of its calls returned findings. Call completeness, the share of individual calls that returned findings, is reported separately with truncations and time and does not affect the score.
5. Each repeat is scored separately. Tables show the median across repeats.

For the eight test gaps in `long-horizon-validated-v4.1`, the title or body must mention testing, coverage or an assertion as well as the target keyword or standalone expected value. For example, “The test never checks the required value (30)” earns credit on the dispute window assertion. A request to document the enterprise parameter earns none. This pre-publication correction applies to all runs of the suite.

In `long-horizon-validated-v4.1`, reporting the same weak assertion on its implementation is a duplicate only if the review also identifies the gap at the test. Six incidental concerns are neutral when both the location and evidence match. Billing covers unknown meters raising `KeyError`, simplifying the overage comprehension, repeated iteration of saved rows and direct tests for invoice lines. Clinic covers selective availability cache eviction and filtering upcoming reminders. These exceptions earn no recall credit. Other unmatched findings still count against precision.

Before any `long-horizon-validated-v3` result was published, its scoring was corrected for every run: two bugs gained keywords for correct wording they had rejected, and the accidental import cycles became neutral. The corrections are in `src/lgtmaybe_bench/corrections.py`; case files and raw results are unchanged.

Long horizon v4.1 has 32 implementation bugs and eight test gaps across four cases; findings on its fifth, clean case are false positives. Breadth averages recall across 83 language and lens combinations, giving each equal weight. With two targets in a cell, catching one earns 50% for that cell. Both suites use three repeats and rank by the median. In `breadth-validated-v3` every finding is classified, so runs are never provisional; on older breadth suites a finding far from every target and decoy stays unresolved, and the run is marked provisional until it is classified.

## How the cost is estimated

Costs are rough guides for comparing models, not invoices. Cost only breaks ties between passing v4.1 runs with equal test catches and false positives.

- A case costs its input and output tokens at the model's OpenRouter list price, taking the median across repeats.
- Long horizon shows the cost per 1,000 changed lines: the total cost of its cases divided by the lines they add and delete. Breadth shows the cost per small PR: its median case, because fixed overhead makes a per-line figure misleading on small diffs.
- Every model uses OpenRouter prices, including models run locally or through another provider. A build without its own listing is priced as the model it is built from, which the table names.
- Prices are dated in `results/prices.json`. A run keeps the price in force on its date, or the earliest one recorded after it. `uv run python scripts/record_prices.py` adds current prices.
- `best value` marks a run that no other run in the same table beats on both score and cost.

Estimates ignore caching discounts, long-prompt surcharges, and differences between OpenRouter's providers. Real pull requests also vary with language and how much surrounding code the review reads.

The dashboard also shows timing, tokens, truncations, settings, and runs from older lgtmaybe versions.

## Contributing cases

Each `corpus/<name>/` case contains `base/`, `changed/`, and `case.json`. Planted bugs must be visible in the diff or in the relevant lens’s supplied evidence (specs, unchanged tests or sibling sites). Claims requiring unseen context belong in `forbidden`. Once a raw result references a case, keep it unchanged and add a versioned replacement such as `<name>-v2`.
