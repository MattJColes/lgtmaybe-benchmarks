## ADDED Requirements

### Requirement: Long-horizon v2 suite
`long-horizon-validated-v2` SHALL contain `python-context-{small,medium,large,xlarge}-v3` and `python-context-clean-large-v2`. Each `-v3` case SHALL have the same trees, metadata and targets as its `-v2` predecessor, each target's keywords SHALL begin with every predecessor keyword in order, and alternate lines SHALL only be added, never moved.

#### Scenario: Finding on the declaration the fix changes
- **WHEN** a finding on the `seen` list declaration says the membership scan is quadratic
- **THEN** it matches the quadratic target in the `-v3` case and does not in the `-v2` case

#### Scenario: Invalid alternate line
- **WHEN** a case lists an alternate line outside its file, equal to the catalogue line, or repeated
- **THEN** corpus validation rejects the case

#### Scenario: Published suite
- **WHEN** `long-horizon-validated` is loaded
- **THEN** it still lists the `-v2` cases, and their files are unchanged
