## ADDED Requirements

### Requirement: Linked issue evidence in breadth v3.3
The suite SHALL retain all 93 breadth v3.2 cases unchanged, append one Python spec target and three clean controls, and report results separately.

#### Scenario: A requirement exists only in the issue
- **WHEN** the same patch meets one issue's boundary but violates another's
- **THEN** only the violation is catalogued, and each review receives its own issue snapshot with the patch

#### Scenario: Scope is explicit
- **WHEN** the patch delivers the stated part or uses an equivalent implementation
- **THEN** the case is clean
