## Why
Each breadth v3.1 spec-assertion change deletes its file's only comment and adds an undocumented public function. Most models ask for documentation there, on the gap cases and on their clean controls, and every request counted as a false positive.

## What Changes
Before the suite's first results are published, treat a request to document or comment the changed file of those 14 cases as neutral: it is neither a catch nor a false positive, and it does not fail a clean control.

## Capabilities
### Modified Capabilities
- `benchmark-scoring-reporting` applies correction-supplied neutral findings to breadth scoring.

## Impact
Only `breadth-validated-v3.1` scoring changes. No edits to results or fixtures.
