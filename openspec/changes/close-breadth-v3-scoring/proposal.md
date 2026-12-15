## Why

`AGENTS.md` says scoring is closed-world, but breadth scoring is not: a finding more than three lines from every target and decoy is `unadjudicated` and left out of precision. With the five- to fifteen-line files of `breadth-validated-v2` that was about 2% of findings. `breadth-validated-v3` cases are 60 to 160 lines, so far more findings would go unpenalised, and every run would be labelled provisional because no adjudications exist.

## What Changes

- In `breadth-validated-v3` (and `long-horizon-validated-v3`, whose scoring is already closed-world), a finding far from every catalogued entry is an `unexpected_far` false positive. A stored adjudication still overrides it.
- Suite scoring takes one `strict` flag for the newer suites' rules: duplicates count in neither precision term, and distant findings are false positives. Older suites keep their rules, so published scores do not change.
- Filter replay labels distant findings in strict suites as false positives.
- Per-language and per-lens recall share one averaging helper; results are unchanged.

## Capabilities

### Modified Capabilities

- `benchmark-scoring-reporting`: strict scoring for the newer suites.

## Impact

No raw result changes and nothing re-runs: scores are recomputed from stored findings by `bench report`. `breadth-validated-v3` precision drops for models that report issues away from the planted code.
