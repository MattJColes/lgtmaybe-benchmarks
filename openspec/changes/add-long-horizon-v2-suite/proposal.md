## Why

Long-horizon targets have the same scoring gap `broaden-breadth-v2-keywords` closes for breadth, plus one breadth does not have: a correct finding on a sensible nearby line falls outside the three-line window. Re-scoring the 58 published `long-horizon-validated` runs showed:

- Wording: "Start the loop at index 0 so the first entry is ranked" and "Create a fresh event list for each call" miss the off-by-one and mutable-default keywords.
- Lines: 189 findings call the membership scan quadratic on the `seen: list[str] = []` declaration, four lines above the catalogued `if label in seen:` line. 48 findings say the "constant time" docstring is wrong on the `sorted(...)` call four lines below it. Others name the nested routing loops on the function's `def` line.

`long-horizon-validated` has published runs, so its cases and manifest stay as they are and the fix ships as a new suite.

## What Changes

- Catalogue entries accept an optional `alternate_lines` list. A finding near any of them counts as near the entry. Entries without the field match exactly as before, so no published score changes.
- Add `python-context-{small,medium,large,xlarge}-v3`: byte-identical copies of their `-v2` predecessors apart from their names, appended keywords and alternate lines on five targets.
- Add the `long-horizon-validated-v2` suite: the four `-v3` cases plus the unchanged `python-context-clean-large-v2`.
- Report `long-horizon-validated-v2` in its own section, shown only once a complete canonical run exists. Until then README, `RESULTS.md` and dashboard data stay byte-identical.
- The README's long-horizon run command uses the new suite.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-scoring-reporting`: matching accepts alternate catalogue lines; `long-horizon-validated-v2` is its own leaderboard partition.
- `benchmark-corpus`: adds the `long-horizon-validated-v2` suite and validates alternate lines.

## Impact

`scoring.py` (catalogue parsing and the near check), `corpus.py` (alternate-line validation), `reporting.py` (one suite constant and section), four new corpus directories, one suite manifest, tests and the README. No published case, manifest or raw result changes. No paid model run or runtime dependency is added.
