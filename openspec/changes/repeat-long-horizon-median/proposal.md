## Why

One long-horizon run is too noisy to rank models that sit close together. Measured on 2026-12-07 against the same server and checkpoint, `RadixArk/Qwen4-35B-A3B-NVFP4` scored 57.1%, 56.2%, 65.1% and 49.4% across four runs. DeepSeek V4.1 Flash scored 52.1% and 59.1% on the same lgtmaybe version, and GLM-5.3 Flash scored between 58.5% and 64.0%. The mid-table models (Qwen4-max, GLM, DeepSeek, RadixArk, Ergo) all sit within 52–64%, so the run-to-run spread is as wide as the gaps being ranked.

Breadth already runs three repeats and ranks by the median with a [min–max] range. Long horizon runs one repeat, so each row is a single draw.

## What Changes

- **BREAKING** `canonical-long-horizon` runs three repeats per case and its profile `schema_version` advances from 1 to 2. Every other setting is unchanged: full preset, reflect and recursive on, no output-token cap, provider-resolved reasoning, 100,000-token input cap. A full run takes about three times as long and costs about three times as much.
- Long-horizon leaderboards rank each run by its median score and show the score's [min–max] range, reusing the breadth repeat aggregation. Recall, precision and completeness show their medians.
- Runs recorded with one repeat stay listed, each raw file as its own row ranked by its own score, and their score carries a `(1 run)` marker.
- The `RESULTS.md` all-runs table and the dashboard show every run's score as median [min–max] and mark single-repeat runs `(1 run)`. Dashboard data gains `score_min`, `score_max` and `repeats` per run.
- The median, not the mean or the best run: one bad repeat would drag a mean down, and a best-run rule rewards noise and models with more runs.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: the canonical long-horizon profile schedules three repeats at profile schema version 2.
- `benchmark-scoring-reporting`: long-horizon leaderboards rank by median, show the score range, and mark single-repeat runs.

## Impact

`runner.py` changes one profile definition. `reporting.py` adds a score label shared by the long-horizon leaderboard, the `RESULTS.md` all-runs table and the dashboard, and carries repeat count and score range into dashboard data. README result markers, `RESULTS.md` and `dashboard/` are regenerated; ranks, medians and the models listed are unchanged because every stored long-horizon run has one repeat. Raw results are untouched. No new dependencies.
