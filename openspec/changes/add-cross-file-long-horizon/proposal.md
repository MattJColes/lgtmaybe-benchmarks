## Why

`long-horizon-validated-v2` no longer measures whether recall survives a growing diff. Every planted bug is a textbook single-function pattern (f-string SQL, `range(1, …)`, a mutable default, `utcnow()`), so a reviewer finds each one by reading a single function, whatever the diff size. Swift-Qwen4 35B on lgtmaybe 4.1.0 scored recall 1.00, and its five 3.1.7 runs rescore at 0.97–1.00. Recall has saturated, so the suite ranks models on false positives alone.

## What Changes

- Add a deterministic generator for cross-file long-horizon cases. Each defect-bearing case plants eight bugs, at the same relative positions as before. Each bug needs two places in the diff read together: a producer function and a consumer about half the diff away, in another module. The distance grows with diff size, which is the property the suite measures.
- The eight bugs: a renamed dictionary key read under its old name; a credit total in cents subtracted from a balance in dollars; swapped positional arguments; a bulk purge that calls a remover documented as unchecked, where the single-record path checks the admin role; an exchange rate applied in the wrong direction; a linear lookup called once per update; a `None` return subscripted unchecked; and a "newest first" helper that returns the oldest entries. The consumer alone gives none of them away: neutral names, the unit or direction stated only in the producer, every parameter used. Keywords name the producer's side or the problem, not a guess from the consumer.
- Each target lists both functions as `spans`, so a finding anywhere in either counts; the suite treats repeat findings on a caught bug as neutral.
- The bug-to-slot assignment rotates with case size, so position and difficulty are not confounded. Imports sit at module level unless that would close a cycle.
- Every case also carries four decoys that look wrong but are correct: parameterised and limited SQL, a header-skipping `range(1, …)` comprehension, a `None` default, and timezone-aware `now()`. Under closed-world scoring a finding on a decoy is a false positive. Rate filler uses a correct progressive-bracket function, so the planted and filler code passes ruff's pyflakes, bugbear and perflint rules.
- Add `python-cross-file-{small,medium,large,xlarge}-v1` (about 400 to 7,800 lines, diffs of about 570 to 2,600 changed lines) and `python-cross-file-clean-large-v1` (decoys only), and the `long-horizon-validated-v3` suite. The xlarge case stays about 12% below lgtmaybe's 96k-token batch budget so every pair is reviewed in one batch. Commit messages state how many helpers each change replaces and that it renames parameters and retunes constants.
- Report `long-horizon-validated-v3` in its own long-horizon section.

## Capabilities

### Modified Capabilities

- `benchmark-corpus`: adds the `long-horizon-validated-v3` suite of cross-file cases with decoys.
- `benchmark-scoring-reporting`: `long-horizon-validated-v3` is its own leaderboard partition.

## Impact

A new generator module and one-shot script, five new corpus directories, one suite manifest, one reporting constant, tests and README. No existing case, manifest or raw result changes, and nothing runs a paid model.
