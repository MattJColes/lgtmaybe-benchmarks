## ADDED Requirements

### Requirement: Scoring corrections before first publication
A suite's scoring MAY be corrected only before its first results are published. A correction SHALL apply to every run on that suite, SHALL leave case files and raw results unchanged, and SHALL NOT affect any other suite.

#### Scenario: Correct wording for a planted bug
- **WHEN** a `long-horizon-validated-v3` finding on the swapped reservation arguments says to pass the warehouse before the SKU
- **THEN** that planted bug counts as caught

#### Scenario: Another comment on the same lines
- **WHEN** a finding on those lines only asks for a test or a clearer docstring
- **THEN** it remains a false positive

#### Scenario: Unplanted import cycle
- **WHEN** a `long-horizon-validated-v3` finding names an import cycle in its title and is near an import that closes a real, unplanted cycle
- **THEN** it counts in neither precision term

#### Scenario: Run on another suite
- **WHEN** the same finding is reported in a run on any other suite
- **THEN** it is scored without the correction
