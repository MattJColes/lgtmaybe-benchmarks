## Why

lgtmaybe 4.0.0 changes what a review does: `fast` now makes five calls per batch and restores the architecture lens, and the feature-completeness lens is new. Scores recorded with 3.x and earlier measure a different review, so ranking them beside 4.0 runs misleads readers. The README and `RESULTS.md` should refer only to lgtmaybe 4.x benchmarks.

## What Changes

- `README.md` result tables and `RESULTS.md` include only runs recorded with lgtmaybe 4.0 or later.
- The dashboard and `dashboard/data.json` keep every run, filterable by lgtmaybe version, as evidence.
- Raw results are unchanged.
- The hand-written README text describes only `breadth-validated-v2` and `long-horizon-validated-v2`, the suites 4.x runs use.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-scoring-reporting`: generated Markdown reports filter runs by lgtmaybe major version.

## Impact

- `src/lgtmaybe_bench/reporting.py` filters runs before rendering Markdown.
- Generated `README.md` and `RESULTS.md` drop pre-4.0 rows; `dashboard/` is unchanged apart from new runs.
- No new runtime dependencies and no raw schema change.
