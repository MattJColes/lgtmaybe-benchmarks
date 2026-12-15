## ADDED Requirements

### Requirement: Hardened breadth suite
`breadth-validated-v3` SHALL have the `breadth-validated-v2` matrix shape. It SHALL list the `breadth-validated-v2` cases in order, with each core language's runtime-safety, efficiency-design, contract-evolution and architecture cases replaced by new versions whose targets for the security, correctness, performance, tests, documentation, intent and architecture lenses need reasoning across functions, files or semantics. Each replacement SHALL catalogue at least one correct-but-suspicious decoy as a forbidden finding.

#### Scenario: Validate the v3 matrix
- **WHEN** `breadth-validated-v3` is validated
- **THEN** it has 53 cases and 83 language/lens cells, each core language has seven cases, and each has two clean cases except Dart, which has three

#### Scenario: Carry unsaturated cases
- **WHEN** a v2 case has no target for a saturated lens
- **THEN** v3 lists the same case version unchanged

#### Scenario: Decoy does not credit a target
- **WHEN** a finding on a decoy line uses the decoy's keywords
- **THEN** it matches no expected target in that case
