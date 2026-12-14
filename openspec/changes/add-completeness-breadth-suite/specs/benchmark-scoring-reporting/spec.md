## ADDED Requirements

### Requirement: Completeness breadth ranking
`breadth-completeness` SHALL rank in its own README and RESULTS section, never with `breadth-validated` or `breadth`. Its balanced recall SHALL be the mean over its 76 primary cells. Until it has a complete canonical run, its section SHALL say so, and `breadth-validated` SHALL keep its ranking unchanged.

#### Scenario: No completeness runs yet
- **WHEN** no complete canonical `breadth-completeness` run exists
- **THEN** the README states that, and the validated breadth table is unchanged

#### Scenario: Balanced recall over 76 cells
- **WHEN** a model catches every completeness target and nothing else changes
- **THEN** its balanced recall rises by the six completeness cells' share of 76, not of 70

#### Scenario: Completeness lens and call completeness
- **WHEN** a report shows both the completeness lens's recall and the share of lens calls that returned parseable findings
- **THEN** the two carry distinct labels, so neither reads as the other
