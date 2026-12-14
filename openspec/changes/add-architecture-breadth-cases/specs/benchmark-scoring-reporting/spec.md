## ADDED Requirements

### Requirement: Architecture breadth leaderboard partition
Reports SHALL rank complete canonical `breadth-validated-v2` runs in their own section, separate from `breadth-validated`, with an architecture column among the per-lens metrics. When no such run exists, the section SHALL be omitted and every generated artifact SHALL stay byte-identical to the output without this suite.

#### Scenario: No v2 run yet
- **WHEN** `bench report` runs over raw results that contain no `breadth-validated-v2` run
- **THEN** README, `RESULTS.md` and dashboard data are unchanged

#### Scenario: A complete v2 canonical run exists
- **WHEN** a complete `breadth-validated-v2` run with the `canonical-breadth` profile is stored
- **THEN** it appears in its own ranked section and is never ranked with `breadth-validated` runs

#### Scenario: Filter by architecture
- **WHEN** a reader filters the dashboard by lens
- **THEN** `architecture` is offered and runs without architecture targets show no value for it
