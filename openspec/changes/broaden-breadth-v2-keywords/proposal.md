## Why

A breadth target counts as caught only when a finding within three lines contains one of its keywords. The keywords for five targets are too narrow, so many correct findings score as both a miss and a false positive. Re-scoring the 44 published `breadth-validated` runs from December 2026 showed findings such as "Return all rows instead of dropping the first one", "Assert exact rows returned, not just non-None", "Restore the batched load_many call instead of one load per id", "Flatten the nested ifs into one condition" and "Keep fetch_user backward compatible" all failing to match the bug they name. Precision and recall then understate every model, and anyone tuning lgtmaybe against those numbers would teach it to stay quiet about bugs it reports correctly.

Published cases are immutable and published runs are never reclassified, so the fix ships as versioned cases in `breadth-validated-v2`, which has no published run yet.

## What Changes

- Add 21 `-v3` cases: `<language>-runtime-safety-v3`, `<language>-efficiency-design-v3` and `<language>-contract-evolution-v3` for the seven core languages. Each is a byte-identical copy of its `-v2` predecessor except for its name and extra keywords appended to five targets. No keyword is removed, so every finding that matched before still matches.
- Point `breadth-validated-v2` at the `-v3` cases in place of their predecessors. Its order, case count, language/lens cells and clean cases stay the same.
- `breadth-validated` and every published case keep their manifests and files unchanged.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-corpus`: `breadth-validated-v2` uses keyword-broadened replacements for three case families.

## Impact

21 new corpus directories, one suite manifest, corpus tests and the README suite description. No scorer, reporting or published-result change; the generated README tables, `RESULTS.md` and dashboard stay byte-identical. No paid model run or runtime dependency is added.
