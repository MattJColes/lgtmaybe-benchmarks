## Why

A run reviews its observations one at a time. Most models finish a canonical breadth run (53 cases, three repeats) in a few hours, but a slow reasoning model does not. `qwen/qwen3.8-flash` spends about 95% of its output on reasoning at roughly 44 tokens a second, so one breadth observation takes 6 to 16 minutes and the full run would take more than a day. That outlasts the temporary provider key it was given, and a session that holds the run open for that long is fragile. lgtmaybe already reviews every lens of one case at once, so the only remaining speed-up is to review several cases at once.

## What Changes

- Add `bench run --case-jobs N`, the number of observations reviewed at the same time. It defaults to 1, which keeps today's sequential behaviour.
- Each concurrent observation builds its own temporary case repository and runs its own lgtmaybe process. Only the main thread writes the raw result, stores audit traces and decides when to stop.
- The raw result always lists observations in schedule order (repeat, then case), whatever order they finished in, so a parallel run reads like a sequential one.
- A canonical full-corpus run still stops at its first failed observation: no further observation starts, and the record becomes `ineligible`. Observations already running when the failure arrives are left to finish and are not recorded.
- The raw configuration records `case_jobs`. It changes only scheduling, so it is not a diagnostic override and leaves a canonical run canonical.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: runs may review several observations concurrently while keeping checkpoint, ordering and fail-fast guarantees.

## Impact

- `src/lgtmaybe_bench/cli.py` gains `--case-jobs`.
- `src/lgtmaybe_bench/runner.py` schedules observations through a thread pool from the standard library.
- Raw records gain `configuration.case_jobs`. Records without it read as 1. Published raw results are untouched.
- No new runtime dependency, no corpus change, and no change to any score.
