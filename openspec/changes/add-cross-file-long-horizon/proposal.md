## Why

`long-horizon-validated-v2` no longer measures whether recall survives a growing diff. Every planted bug is a textbook single-function pattern (f-string SQL, `range(1, …)`, a mutable default, `utcnow()`), so a reviewer finds each one by reading a single function, whatever the diff size. Swift-Qwen4 35B on lgtmaybe 4.1.0 scored recall 1.00, and its five 3.1.7 runs rescore at 0.97–1.00. Recall has saturated, so the suite ranks models on false positives alone.

## What Changes

- Add a deterministic generator for cross-file long-horizon cases. Each defect-bearing case plants eight bugs, at the same relative positions as before. Each bug needs two places in the diff read together: a producer function and a consumer about half the diff away, in another module. The distance grows with diff size, which is the property the suite measures.
- The eight bugs: a renamed dictionary key read under its old name; cents passed where dollars are expected; swapped positional arguments; a bulk delete that skips the admin check its single-record sibling applies; a rate cache keyed without the currency; a linear lookup called once per update; a `None` return subscripted unchecked; and a "newest first" helper that returns the oldest entries.
- Every case also carries four decoys that look wrong but are correct: parameterised SQL, a header-skipping `range(1, …)`, a `None` default, and timezone-aware `now()`. Under closed-world scoring a finding on a decoy is a false positive.
- Add `python-cross-file-{small,medium,large,xlarge}-v1` (600 to 9,000 changed lines) and `python-cross-file-clean-large-v1` (decoys only), and the `long-horizon-validated-v3` suite. Commit messages describe each change accurately.
- Report `long-horizon-validated-v3` in its own long-horizon section.

## Capabilities

### Modified Capabilities

- `benchmark-corpus`: adds the `long-horizon-validated-v3` suite of cross-file cases with decoys.
- `benchmark-scoring-reporting`: `long-horizon-validated-v3` is its own leaderboard partition.

## Impact

A new generator module and one-shot script, five new corpus directories, one suite manifest, one reporting constant, tests and README. No existing case, manifest or raw result changes, and nothing runs a paid model.
