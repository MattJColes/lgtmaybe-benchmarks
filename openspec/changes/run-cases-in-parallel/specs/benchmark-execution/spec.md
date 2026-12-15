## ADDED Requirements

### Requirement: Concurrent observations
`bench run` SHALL accept `--case-jobs N`, a positive number of observations reviewed at the same time, defaulting to 1. Each concurrent observation SHALL use its own temporary case repository and lgtmaybe process. Only one thread SHALL write the raw result and store audit traces. The raw result SHALL list observations in schedule order, by repeat then case, whatever order they completed in, and SHALL record `case_jobs` in its configuration. `case_jobs` SHALL NOT make a run diagnostic. A canonical full-corpus run SHALL start no further observation after its first failed observation and SHALL be recorded `ineligible` as a sequential run would be.

#### Scenario: Parallel run matches a sequential one
- **WHEN** a run uses `--case-jobs 3`
- **THEN** it completes with the same observations, in the same schedule order, as a sequential run and records `case_jobs` as 3

#### Scenario: Default stays sequential
- **WHEN** a run omits `--case-jobs`
- **THEN** observations are reviewed one at a time and the configuration records `case_jobs` as 1

#### Scenario: Parallel canonical run fails fast
- **WHEN** a canonical full-corpus run with several case jobs sees a failed observation
- **THEN** no further observation starts and the record is `ineligible` with a termination naming the failed observation

#### Scenario: Reject a non-positive value
- **WHEN** `--case-jobs 0` is given
- **THEN** the command fails before any review
