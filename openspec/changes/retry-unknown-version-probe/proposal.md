## Why

Before each case, the runner checks the lgtmaybe version. During a network outage the probe returned `unknown`. The runner reported that as "lgtmaybe version changed during run: expected lgtmaybe 3.1.3, got unknown" and aborted two canonical breadth runs, one of them 79 of 96 observations in. The version had not changed; the probe just couldn't verify it.

## What Changes

- When a check during a run returns `unknown` but the run started with a known version, re-probe after 10, 30 and 90 seconds. Any genuine mismatch, and a version still `unknown` after the last retry, fail loudly as before.
- No retry when the version was already `unknown` at the start of the run.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: A transient unknown version probe is retried before it stops a run.

## Impact

- `src/lgtmaybe_bench/runner.py` version check and `tests/test_runner.py`.
- No scoring, corpus, raw-result, report, or dependency changes.
