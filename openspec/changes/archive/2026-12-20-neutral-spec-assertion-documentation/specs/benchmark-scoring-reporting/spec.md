## ADDED Requirements

### Requirement: Breadth v3.1 documentation requests
The scorer SHALL treat a `breadth-validated-v3.1` spec-assertion finding in the changed file whose title asks for documentation or a comment as neutral. A neutral finding SHALL count in neither precision term and SHALL NOT fail a clean control.

#### Scenario: Clean control asks for a doc comment
- **WHEN** the only finding on a clean spec-assertion control asks for a doc comment on the new function
- **THEN** the control passes and precision is unchanged
