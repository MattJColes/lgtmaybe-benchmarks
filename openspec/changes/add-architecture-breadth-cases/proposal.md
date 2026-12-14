## Why

lgtmaybe proposes restoring a narrower architecture lens as a default review call (MattJColes/lgtmaybe#938). Its narrower scope is meant to make it quieter, but neither the lens's recall nor its effect on false positives has ever been measured against real models. The validated breadth suite has no architecture targets and no clean changes that tempt design nitpicks, so it can show neither whether a model catches real boundary problems nor whether it invents structural complaints about correct code.

## What Changes

- Accept `architecture` as a catalogued lens.
- Add seven immutable defect cases, `<language>-architecture-v1`, one per core language. Each plants exactly one architecture target that the diff alone proves. Between them they cover the lens's three checks: dependency direction across an existing boundary, reaching across a boundary, and a broken contract against a shown base.
- Add seven immutable clean cases, `<language>-design-clean-v1`. Each is a correct change built around a design-taste trap (a single-caller helper, a same-layer import, a port implementation that only forwards) and catalogues the tempting claims as forbidden findings.
- Add a new suite, `breadth-validated-v2`: the 32 `breadth-validated` cases plus these 14, giving 46 cases, 77 language/lens cells and 16 clean cases. `breadth-validated` stays unchanged, with its published runs and leaderboard.
- Report `breadth-validated-v2` runs in their own leaderboard section, which appears only once a complete canonical run exists. Until then the generated README and `RESULTS.md` stay byte-identical.
- The default `bench run` suite stays `breadth-validated` until an lgtmaybe release ships the architecture lens, because a release without it would score zero on seven cells.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-corpus`: catalogues the architecture lens and defines the `breadth-validated-v2` matrix.
- `benchmark-scoring-reporting`: reports `breadth-validated-v2` as its own leaderboard partition.

## Impact

New corpus case directories and one suite manifest; `corpus.py` lens set and matrix validation; reporting suite constants, the architecture per-lens column and the dashboard filter; tests. No published case, suite manifest or raw result changes. No paid model run or runtime dependency is added.
