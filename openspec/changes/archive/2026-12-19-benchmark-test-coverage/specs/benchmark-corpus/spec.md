## MODIFIED Requirements
### Requirement: Adjudicable and forbidden findings
Every expected finding SHALL be discoverable from the changed diff itself or, for a spec assertion or coverage gap, the diff plus the corresponding requirement or unchanged test shown to that lens, except a `feature-completeness` target, which SHALL be discoverable from the diff plus the unchanged sibling-site files lgtmaybe shows its feature-completeness lens. Claims that require unavailable or deliberately unshown context SHALL be represented as forbidden findings instead of expected findings.

#### Scenario: Context-dependent plausible claim
- **WHEN** a changed line looks unsafe but the relevant guard exists outside the reviewed diff
- **THEN** the case catalogues that claim as forbidden and identifies the misleading line and keywords

#### Scenario: Sibling-site gap
- **WHEN** the diff adds a member to a set and an unchanged file lists the set's other members but not the new one
- **THEN** the case may catalogue that file's listing as a `feature-completeness` target


#### Scenario: Unchanged tests
- **WHEN** an unchanged test is required to judge coverage
- **THEN** the prompt must show that test alongside the changed production branch

## ADDED Requirements
### Requirement: Paired test coverage cases
Breadth v3.1 SHALL extend v3 with a weak assertion and correct control per core language and a missing branch test and covered control per core language except Dart. Long-horizon v4.1 SHALL add two independent test gaps per defect case and valid controls in its clean case.

#### Scenario: Matrix
- **WHEN** validating breadth v3.1
- **THEN** expect 79 cases and 83 language and lens cells
