## Why

Generated reports show each score as a median with a `[min–max]` range, for example `67.3% [62.5–71.4%]`. Readers compare models by one number, and the ranges make the tables harder to scan and get copied into docs as spreads.

## What Changes

- `README.md`, `RESULTS.md` and the dashboard render each metric as its median across repeats, with no `[min–max]` range.
- `(1 run)` and `provisional` markers stay.
- Raw results and dashboard data keep the minimum and maximum, so the spread remains available as evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-scoring-reporting`: repeat aggregation renders medians only.

## Impact

- `src/lgtmaybe_bench/reporting.py` renders medians and drops the dashboard's range text.
- Generated `README.md`, `RESULTS.md` and `dashboard/` change format only; no score changes.
- No new runtime dependencies and no raw schema change.
