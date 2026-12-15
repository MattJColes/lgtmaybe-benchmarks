## 1. Behavioural coverage

- [x] 1.1 Write failing tests: a review rate-limited once then successful records no failure and one retry.
- [x] 1.2 Write failing tests: a canonical review rate-limited on every attempt is reviewed four times and the run becomes `ineligible`.
- [x] 1.3 Write failing tests: other failures and partly rate-limited reviews are not retried and record no retries.

## 2. Execution

- [x] 2.1 Detect fully rate-limited reviews and retry them on a fresh repository with bounded waits, recording each attempt.

## 3. Documentation

- [x] 3.1 Document the retry beside the fail-fast rule in the README.

## 4. Verification

- [x] 4.1 Run pytest, ruff format check, ruff lint, and mypy.
- [x] 4.2 Regenerate reports and confirm the leaderboard holds the same models with identical metrics.
