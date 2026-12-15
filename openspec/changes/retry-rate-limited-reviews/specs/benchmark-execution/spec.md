## ADDED Requirements

### Requirement: Retry fully rate-limited reviews
When lgtmaybe exits non-zero reporting that every review call failed, and the error names `RateLimitError`, the runner SHALL rerun that observation on a fresh case repository after waiting, up to three times, waiting 2, 5 and 10 minutes. It SHALL record each rate-limited attempt on the observation as `rate_limit_retries` with its exit code, wall time and final error line, and record an empty list when none happened. Any other failure, including a review in which only some calls were rate-limited, SHALL NOT be retried. An observation still rate-limited after its last retry SHALL count as failed, and a canonical full-corpus run SHALL stop and be recorded `ineligible` as for any other failure.

#### Scenario: Recover from a busy provider
- **WHEN** a review's every call is rate-limited once and the rerun succeeds
- **THEN** the observation records no failure, its findings come from the rerun, and `rate_limit_retries` holds the rate-limited attempt

#### Scenario: Retries run out
- **WHEN** a canonical full-corpus run's review is rate-limited on every attempt
- **THEN** it is reviewed four times in total, recorded as failed with three retries, and the run becomes `ineligible`

#### Scenario: Other failures are not retried
- **WHEN** a review fails for any other reason, or only some of its calls were rate-limited
- **THEN** it is reviewed once and `rate_limit_retries` is empty
