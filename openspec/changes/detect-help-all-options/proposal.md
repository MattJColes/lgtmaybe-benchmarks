## Why

lgtmaybe 3.1 moved advanced review options, including `--profile-json` and `--audit-jsonl`, from `review --help` to `review --help-all`. The runner detects those options in `review --help` only, so against 3.1.2 it never requests structured profile or audit output. lgtmaybe 3.1 also writes the human profile table to stderr, so every successful review fails with "lgtmaybe review succeeded without usable profile call telemetry" and no current release can be benchmarked.

## What Changes

- Detect optional review options in `review --help-all` first, then fall back to `review --help` for releases without that flag.
- Add a behavioural test with a fake lgtmaybe that lists the options only under `--help-all`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: Optional lgtmaybe options are detected in full and standard help output.

## Impact

- `src/lgtmaybe_bench/runner.py` option detection and `tests/test_runner.py`.
- No scoring, corpus, raw-result, profile, or dependency changes. Stored raw results are untouched.
