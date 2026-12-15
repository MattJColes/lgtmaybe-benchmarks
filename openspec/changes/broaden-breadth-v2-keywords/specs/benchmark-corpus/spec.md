## ADDED Requirements

### Requirement: Keyword-broadened breadth replacements
`breadth-validated-v2` SHALL use a `-v3` replacement for each core language's runtime-safety, efficiency-design and contract-evolution case. Each replacement SHALL have the same base and changed trees, metadata and targets as its `-v2` predecessor, and each target's keywords SHALL begin with every predecessor keyword in order, so the replacement credits every finding the predecessor did.

#### Scenario: Paraphrased finding
- **WHEN** a finding at a target's line says "Return all rows instead of dropping the first one"
- **THEN** it matches the first-row target in the `-v3` case and does not in the `-v2` case

#### Scenario: Published suite
- **WHEN** `breadth-validated` is loaded
- **THEN** it still lists the `-v2` cases, and their files are unchanged

#### Scenario: Independent targets
- **WHEN** any keyword of a `-v3` target is used as a finding title at that target's line
- **THEN** the finding matches that target and no other
