## Why

OpenRouter serves `qwen/qwen3.8-flash` through one upstream provider whose capacity is shared by every OpenRouter user. When that provider is busy it rejects calls with "temporarily rate-limited upstream". lgtmaybe then reports that every review call failed and exits non-zero within about 30 seconds. A canonical full-corpus run stops at its first failed observation, so one busy moment ends a breadth run that needs about 13 hours. Two breadth attempts stopped this way after 1 and 6 observations.

Such an observation holds no model output. Nothing was reviewed, so it says nothing about the model's quality; it records the provider's capacity at that minute. Repeating it later measures the model rather than other people's traffic.

## What Changes

- When lgtmaybe exits non-zero, reports that every review call failed, and names `RateLimitError`, bench waits and reruns that observation on a fresh case repository. It waits 2, 5 and 10 minutes before up to three retries.
- Every rate-limited attempt is kept on the observation as `rate_limit_retries`, with its exit code, wall time and final error line, so the evidence is never discarded.
- Any other failure, including a review in which only some calls were rate-limited, still fails as today. A canonical run whose retries are exhausted still stops and becomes `ineligible`.
- Wall time and tokens of the recorded observation come from the attempt that completed. Rate-limited attempts made no successful calls, so they add no tokens.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-execution`: observations whose every call was rate-limited are retried a bounded number of times before they count as failures.

## Impact

- `src/lgtmaybe_bench/runner.py` detects fully rate-limited reviews and retries them.
- New raw observations gain `rate_limit_retries`, empty when none happened. Records without it read as empty. Published raw results are untouched.
- No new runtime dependency, no corpus change, and no change to how any observation is scored.
