## ADDED Requirements

### Requirement: Architecture lens coverage
The `breadth-validated-v2` suite SHALL contain every `breadth-validated` case plus, for each of the seven core languages, one defect-bearing case with exactly one primary `architecture` target and one clean case whose trap is a design preference. Every architecture target SHALL be provable from the diff, with both ends of the boundary or contract present in the changed tree.

#### Scenario: Validate the v2 breadth matrix
- **WHEN** `breadth-validated-v2` is validated
- **THEN** all 77 language/lens cells have exactly one primary target, each core language has six cases including two clean ones, and the cross-cutting cases are unchanged

#### Scenario: Validate the published breadth matrix
- **WHEN** `breadth-validated` is validated after `architecture` joins the lens catalogue
- **THEN** it still requires exactly its 70 language/lens cells and no architecture cell

#### Scenario: Catalogue a design-taste trap
- **WHEN** a clean architecture-trap case tempts a claim such as extracting an interface for a single caller
- **THEN** the case lists that claim as a forbidden `architecture` finding with its line and keywords

#### Scenario: Context-dependent contract claim
- **WHEN** a plausible contract or layering claim would rest on code outside the changed tree
- **THEN** the case catalogues it as forbidden rather than expected
