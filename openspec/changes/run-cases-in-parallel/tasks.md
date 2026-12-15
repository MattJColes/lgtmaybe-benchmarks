## 1. Behavioural coverage

- [x] 1.1 Write failing tests: a run with `case_jobs` 3 reviews observations concurrently, completes, lists them in schedule order and records `case_jobs`.
- [x] 1.2 Write failing tests: a run without `case_jobs` records 1 and stays sequential.
- [x] 1.3 Write failing tests: a parallel canonical full-corpus run stops at its first failure, starts no observation beyond those already running, and records `ineligible`.
- [x] 1.4 Write failing tests: `bench run --case-jobs 0` fails before any review.

## 2. Execution

- [x] 2.1 Add `--case-jobs` to `bench run` and validate it.
- [x] 2.2 Schedule observations through a thread pool with a single writer, schedule-ordered records and fail-fast cancellation.

## 3. Documentation

- [x] 3.1 Document `--case-jobs` in the README beside the run commands.

## 4. Verification

- [x] 4.1 Run pytest, ruff format check, ruff lint, and mypy.
- [x] 4.2 Regenerate reports and confirm the leaderboard holds the same models with identical metrics.
