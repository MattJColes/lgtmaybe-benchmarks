## Why
lgtmaybe 4.8 adds cross-file and duplicate checks that never report a finding count. The scorer read each as a failed lens, so complete long-horizon v4.1 runs showed 63–72% completeness and lost that share of their score.

## What Changes
Treat these stages like reflection: leave them out of completeness and report their errors as stage failures.

## Capabilities
### Modified Capabilities
- `benchmark-scoring-reporting` excludes the new stages from completeness.

## Impact
Applies to every run. No stored run before lgtmaybe 4.8 contains these stages, so published scores do not change. No edits to results or fixtures.
