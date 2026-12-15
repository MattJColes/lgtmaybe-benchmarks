## Why

`long-horizon-validated-v3` no longer separates the strongest models, and its diff size does not make review harder. Across the 28 models with complete runs on 2026-12-15:

- Two reach 100%, and seven find every planted bug in every case and repeat.
- Pooled recall is flat as diffs grow from 543 to 2,267 changed lines: 75%, 77%, 77%, 75%. The suite exists to test whether recall survives a growing diff.

The sizes themselves are realistic. LinearB reports a 75th percentile of 408 changed lines for AI-assisted pull requests, and Aidealy found that 13% of agent pull requests in about 400 open-source projects add more than 1,000 lines. The bugs are what is too easy: each needs only two functions, the same eight repeat in every case, and the surrounding code is template filler that is easy to dismiss.

## What Changes

- Add `long-horizon-validated-v4`: four defect-bearing Python cases of about 750, 1,600, 2,500 and 4,800 changed lines, and one clean case of about 1,600.
- Plant 32 different bugs, eight per case. Each needs at least three places in the diff read together.
- Replace template filler with code shaped like real AI-written pull requests: one feature per case, with its tests, refactors and near-duplicate helpers.
- Add two checks before publication: an audit for unplanted defects, and a list of unmatched findings that sit on a planted bug. Both problems needed a scoring correction in v3.
- Pilot the suite on five models, and publish it only if the best pilot score is below 85%.

## Non-goals

- Bugs that depend on code lgtmaybe does not send to the model. Those measure lgtmaybe's retrieval, not the model.
- A 10,000-line case. Consider it only if recall falls at 5,000 lines.
- Any change to v3, its results, or scores on other suites.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-corpus`: adds the `long-horizon-validated-v4` suite and the checks a new long-horizon suite passes before publication.

## Impact

- Five new corpus cases, one suite manifest, tests, one reporting constant and the README. No new runtime dependency.
- Every model needs a fresh run, and v4 scores are never ranked with v3.
- A run costs about 1.8 times a v3 run, because it reviews about 1.8 times as many changed lines. `design.md` has estimates.
