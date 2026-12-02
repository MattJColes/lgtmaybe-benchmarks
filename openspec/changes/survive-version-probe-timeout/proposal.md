## Why

During a network outage, `uv tool run --from lgtmaybe==<version> lgtmaybe --version` took longer than its 30-second limit. `_lgtmaybe_version` doesn't catch `subprocess.TimeoutExpired`, so the benchmark crashed with a traceback in the middle of a canonical run. The raw result was left `in_progress`, with no termination record.

## What Changes

- A version probe that hangs or cannot start counts as a failed probe, the same as a non-zero exit. The probe reports `unknown`.
- Add a behavioural test for a hung version probe.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: A hung lgtmaybe version probe reports an unknown version instead of crashing the runner.

## Impact

- `src/lgtmaybe_bench/runner.py` version probing and `tests/test_runner.py`.
- No scoring, corpus, raw-result, report, or dependency changes.
