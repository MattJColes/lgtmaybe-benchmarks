## ADDED Requirements

### Requirement: Feature-completeness in v2 ranking
`breadth-validated-v2` balanced recall SHALL be the mean over its 83 primary cells, feature-completeness cells included. Reports SHALL label the feature-completeness lens distinctly from call completeness. `breadth` and `breadth-validated` rankings SHALL stay unchanged.

#### Scenario: Balanced recall over 83 cells
- **WHEN** a model catches every feature-completeness target in a v2 run and nothing else changes
- **THEN** its balanced recall rises by the six feature-completeness cells' share of 83

#### Scenario: Feature-completeness lens and call completeness
- **WHEN** a report shows both the feature-completeness lens's recall and the share of lens calls that returned parseable findings
- **THEN** the two carry distinct labels, so neither reads as the other

#### Scenario: No v2 run yet
- **WHEN** no complete canonical `breadth-validated-v2` run exists
- **THEN** README, `RESULTS.md` and dashboard data are unchanged
