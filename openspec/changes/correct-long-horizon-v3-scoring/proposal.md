## Why

The first `long-horizon-validated-v3` runs, none of them published yet, show that its scoring penalises correct findings:

- **Missing keywords.** "Pass warehouse before sku" and "Index rows by id once instead of scanning per update" describe two planted bugs, but match no catalogue keyword. Each scores as a miss and a false positive.
- **Unplanted import cycles.** The generator placed bug halves in modules that then import each other in the small and medium cases. Models that report these real cycles are charged a false positive.

## What Changes

- For `long-horizon-validated-v3` only, scoring adds keywords to those two entries and treats a finding that names a real, unplanted import cycle as neutral.
- The rule applies to every run on the suite. Case files and raw results do not change, and no model is run again.
- `AGENTS.md` allows such a correction only before a suite's first results are published.

## Capabilities

### Modified Capabilities

- `benchmark-scoring-reporting`: suite-scoped scoring corrections made before first publication.

## Impact

- New `src/lgtmaybe_bench/corrections.py`, used by reports and filter replay.
- No published run uses this suite, so `bench report` leaves `README.md` results, `RESULTS.md` and the dashboard unchanged.
- The keywords were chosen after seeing findings from these runs. Every finding whose class changed was read without its model name.
- The suite separates the strongest models less: two reach 100%. A harder version remains future work.
