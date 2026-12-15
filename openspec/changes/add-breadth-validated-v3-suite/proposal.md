## Why

Partial `breadth-validated-v2` results from 19 models on lgtmaybe 4.1.0 show seven lenses saturated: mean recall is 1.00 for security, 0.96 for architecture and 0.90 to 0.95 for correctness, performance, tests, documentation and intent. Their planted defects are textbook patterns a linter could flag (`shell=True`, `rows[1:]`, a truthiness assertion, a domain module importing an adapter), so every model catches them and the top of the leaderboard compresses to recall 0.96 to 0.97. Complexity, ponytail, spec and feature-completeness still separate models.

## What Changes

- Add a new suite, `breadth-validated-v3`, with the same 53-case language × lens matrix as `breadth-validated-v2`.
- Replace, per core language, the four case families that carry saturated-lens targets with new immutable versions whose defects need reasoning across functions, files or semantics: `<language>-runtime-safety-v4`, `<language>-efficiency-design-v4`, `<language>-contract-evolution-v4` and `<language>-architecture-v2` (28 cases).
- Plant correct-but-suspicious decoys in those cases and catalogue them as forbidden findings, so careless findings cost precision.
- Replace the seven core `<language>-clean-context-v2` cases and `github-actions-clean-context-v2` with genuinely clean `-v3` versions of 20 to 60 added lines with an honest commit message. The v2 versions planted unintended issues (an unpinned action under `pull_request_target`, a pointless one-element collection, a check-then-open race) and caused about a third of stored false positives.
- Give every new target `spans` (the changed function and, for two-place defects, its pair) and severity floors that a hedging reviewer still meets, so credit depends on finding the defect rather than on the anchor line or confidence wording.
- Carry every other v2 case unchanged: feature-completeness, design-clean and Terraform cases, and the GitHub Actions security case.
- `breadth-validated-v2`, its manifest, cases and published runs stay unchanged. The CLI default suite does not change.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-corpus`: defines the `breadth-validated-v3` matrix and its hardened cases.

## Impact

36 new case directories, one suite manifest, one entry in `corpus.BREADTH_SHAPES`, and tests. No published case, manifest or raw result changes. Reporting for the new suite is wired separately and is out of scope here. No runtime dependency or model run is added.
