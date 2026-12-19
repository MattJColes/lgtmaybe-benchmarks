## ADDED Requirements

### Requirement: Long-horizon v4.1 test evidence
For the eight planted test gaps, the scorer SHALL require both a target keyword or standalone expected value and wording about a test gap. Standard location and severity checks still apply.

#### Scenario: Numeric wording
- **WHEN** a finding on the dispute window assertion identifies a weak test and gives the required value as (30)
- **THEN** it counts as a catch

#### Scenario: Unrelated implementation claim
- **WHEN** a finding on a branch discusses its documentation or behaviour without a test concern
- **THEN** it earns no coverage credit
