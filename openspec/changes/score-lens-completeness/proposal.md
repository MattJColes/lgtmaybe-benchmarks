## Why

The completeness factor scales every published score by the share of non-reflection review calls whose `findings` is non-null. lgtmaybe recovers most truncated calls: it retries at lower reasoning effort or splits the batch, and each retry is stored as another `calls[]` entry with the same `label`. The recovered first attempt still counts as a failed call, so a model that loops and then recovers is penalised as if it had lost those lenses, even when no findings were lost.

The factor exists so that a run whose calls mostly failed is not scored on the few that survived. That intent is about lost lenses, not lost attempts. On the stored long-horizon corpus the call-level factor costs Sonnet 5.5 9.4 points and local Qwen4 18 points for lenses that did return findings.

## What Changes

- **BREAKING** The score's `completeness` factor becomes lens completeness: per observation, finding-producing calls are grouped by `label`, and a lens is complete when any of its calls returned parseable findings. Completeness is complete lenses divided by lenses, summed across a repeat's observations. Every published score is recalculated from unchanged raw results.
- The previous call-level measure stays visible as `call completeness` beside truncation and wall-time data in `RESULTS.md`, the dashboard, and diagnostic comparisons. It no longer scales the score.
- Observations without a `calls` array keep the stderr `provider call` fallback, and a run that reports no calls stays unmeasured rather than complete.
- Both suites change together, because both apply the same factor.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-scoring-reporting`: Scale scores by lens completeness and report call completeness separately.

## Impact

`scoring.py` gains `lens_completeness`; `reporting.py` applies it to both suites and carries `call_completeness` into dashboard data, `RESULTS.md`, and diagnostic comparisons. README result markers, `RESULTS.md`, and `dashboard/` are regenerated. Raw results, recall, precision, false positives, and corpus truth are unchanged. No new dependencies.
