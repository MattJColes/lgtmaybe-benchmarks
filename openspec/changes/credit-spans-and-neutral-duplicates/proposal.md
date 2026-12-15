## Why

An independent review of `long-horizon-validated-v3` and `breadth-validated-v3`, checked against stored 3.1.x runs, found two scoring effects that move scores more than real differences in review skill:

- **Anchor habit.** Depending on the model, 9% to 34% of findings on a planted function are anchored on its signature line, often 4 or more lines above the catalogue line. A cross-file defect can also be reported on its producer, in a different file. Both score as a miss plus a false positive, which can move a model by 10 to 20 points.
- **Duplicates.** Across 48 long-horizon runs, 56% of false positives were a second finding on a defect the model had already caught, usually from another lens. Leaving them out reorders models.

## What Changes

- A catalogue entry may list `spans`: inclusive line ranges, in any file, covering the functions that make up the defect. A finding anywhere inside a span is near the entry, in addition to the existing three-line window around the catalogue and alternate lines.
- In `long-horizon-validated-v3` and `breadth-validated-v3`, a finding that matches an already-caught defect is a duplicate and counts in neither precision term. Older suites keep counting duplicates as false positives, so published scores do not change.
- Adjudication history moves to its own module; behaviour is unchanged.

## Capabilities

### Modified Capabilities

- `benchmark-scoring-reporting`: span matching and suite-scoped duplicate handling.

## Impact

Cases without `spans` and runs on older suites score exactly as before; `bench report` leaves `README.md`, `RESULTS.md` and the dashboard unchanged. `AGENTS.md` records the narrower closed-world rule.
