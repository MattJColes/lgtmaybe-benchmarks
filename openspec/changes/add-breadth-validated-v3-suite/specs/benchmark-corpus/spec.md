## ADDED Requirements

### Requirement: Hardened breadth suite
`breadth-validated-v3` SHALL have the `breadth-validated-v2` matrix shape. It SHALL list the `breadth-validated-v2` cases in order, with each core language's runtime-safety, efficiency-design, contract-evolution and architecture cases replaced by new versions whose targets for the security, correctness, performance, tests, documentation, intent and architecture lenses need reasoning across functions, files or semantics. Each replacement SHALL catalogue at least one correct-but-suspicious decoy as a forbidden finding, and each of its targets SHALL list spans covering the changed function and any paired function. The seven core clean-context cases and the GitHub Actions clean case SHALL be replaced by genuinely clean versions of 20 to 60 added lines with a commit message.

#### Scenario: Validate the v3 matrix
- **WHEN** `breadth-validated-v3` is validated
- **THEN** it has 53 cases and 83 language/lens cells, each core language has seven cases, and each has two clean cases except Dart, which has three

#### Scenario: Carry unsaturated cases
- **WHEN** a v2 case has no target for a saturated lens
- **THEN** v3 lists the same case version unchanged

#### Scenario: Clean replacement
- **WHEN** a v3 clean-context case is loaded
- **THEN** it is clean, documents its trap, has a commit message, and adds between 20 and 60 lines

#### Scenario: Decoy does not credit a target
- **WHEN** a finding on a decoy line uses the decoy's keywords
- **THEN** it matches no expected target in that case
