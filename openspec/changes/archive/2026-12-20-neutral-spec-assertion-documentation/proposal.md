## Why
Each breadth v3.1 spec-assertion change deletes its file's only comment and adds an undocumented public function. Most models ask for documentation there, on the gap cases and on their clean controls, and every request counted as a false positive.

## What Changes
Treat a request to document or comment the changed file of those 14 cases as neutral: it is neither a catch nor a false positive, and it does not fail a clean control.

## Capabilities
### Modified Capabilities
- `benchmark-scoring-reporting` applies correction-supplied neutral findings to breadth scoring.

## Impact
An approved exception to the publication freeze: PR #171 published these runs before this correction was merged, so the correction lands after publication. It applies to every run of the suite.

Only `breadth-validated-v3.1` scoring changes. No edits to results or fixtures.
