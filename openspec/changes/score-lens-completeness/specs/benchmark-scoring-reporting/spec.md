## ADDED Requirements

### Requirement: Lens completeness
Where call data is available, each repeat's score SHALL be multiplied by lens completeness. Lens completeness SHALL group each observation's finding-producing calls by lens label, count a lens complete when any of its calls returned a parseable finding count, and equal complete lenses divided by lenses across the repeat's observations. Reflection, triage, and repair stages SHALL NOT count as lenses. Observations without a structured `calls` array SHALL be read from stderr `provider call` records. A repeat reporting no calls SHALL have unknown completeness and an unscaled score. The same factor SHALL apply to the breadth and long-horizon suites.

Call completeness, the share of finding-producing calls that returned a parseable finding count, SHALL remain reported beside truncation and wall-time data in dashboard data, the `RESULTS.md` all-runs table, the dashboard table, and diagnostic comparisons, and SHALL NOT scale the score.

#### Scenario: Truncated lens recovered by a retry
- **WHEN** a lens's first call truncates with no findings and a later call with the same label returns findings
- **THEN** the lens counts as complete and the score is not reduced for it, while call completeness still counts the failed attempt

#### Scenario: Lens with only failed calls
- **WHEN** every call for a lens returns no parseable finding count
- **THEN** the lens counts as incomplete and the score is reduced

#### Scenario: Reflection stage
- **WHEN** a reflection, triage, or repair stage reports no finding count
- **THEN** it is not counted as a lens

#### Scenario: Run predating structured calls
- **WHEN** an observation has no `calls` array but its stderr carries `provider call` records
- **THEN** lens completeness is derived from those records

#### Scenario: Run reporting no calls
- **WHEN** neither `calls` nor stderr `provider call` records exist
- **THEN** completeness is unknown rather than complete and the score is left unscaled
