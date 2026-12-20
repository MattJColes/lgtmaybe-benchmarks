## ADDED Requirements

### Requirement: Cross-file stages and completeness
The scorer SHALL exclude lgtmaybe's cross-file and duplicate-check stages from lens and call completeness, and SHALL report their errors as stage failures.

#### Scenario: Stage without a finding count
- **WHEN** every lens returns findings and a `focus-values` stage reports no finding count
- **THEN** completeness is 100%
