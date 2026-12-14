## MODIFIED Requirements

### Requirement: Adjudicable and forbidden findings
Every expected finding SHALL be discoverable from the changed diff itself, except a `feature-completeness` target, which SHALL be discoverable from the diff plus the unchanged sibling-site files lgtmaybe shows its feature-completeness lens. Claims that require unavailable or deliberately unshown context SHALL be represented as forbidden findings instead of expected findings.

#### Scenario: Context-dependent plausible claim
- **WHEN** a changed line looks unsafe but the relevant guard exists outside the reviewed diff
- **THEN** the case catalogues that claim as forbidden and identifies the misleading line and keywords

#### Scenario: Sibling-site gap
- **WHEN** the diff adds a member to a set and an unchanged file lists the set's other members but not the new one
- **THEN** the case may catalogue that file's listing as a `feature-completeness` target

## ADDED Requirements

### Requirement: Sibling-site feature-completeness targets
A `feature-completeness` entry SHALL name a file present and byte-identical in `base/` and `changed/`. The changed revision SHALL add one member to a container holding at least three other members, and the named file SHALL name at least three quarters of those members but not the new one. Every other lens SHALL keep requiring a changed file.

#### Scenario: Valid sibling-site target
- **WHEN** a case adds `zai` to a five-member enum and catalogues an unchanged factory map naming all five
- **THEN** corpus validation accepts the entry

#### Scenario: Target on a changed file
- **WHEN** a `feature-completeness` entry names a file that differs between `base/` and `changed/`
- **THEN** corpus validation fails before any model call

#### Scenario: Another lens on an unchanged file
- **WHEN** a `correctness` entry names a file that is identical in both revisions
- **THEN** corpus validation fails before any model call

### Requirement: Feature-completeness breadth cases
The `breadth-feature-completeness` suite SHALL contain every `breadth-validated` case unchanged plus one gap case each for Python, TypeScript, JavaScript, Go, Java and Rust, and one clean Dart case. Each gap case SHALL have exactly one `feature-completeness` target and at least one forbidden trap on a sibling site whose default branch is right for the new member. Both revisions SHALL build or parse with the language's normal tooling.

#### Scenario: Validate the feature-completeness matrix
- **WHEN** the `breadth-feature-completeness` suite is validated
- **THEN** it has 39 cases, the 70 `breadth-validated` cells, and exactly one `feature-completeness` cell for each of the six gap languages

#### Scenario: Dart has no feature-completeness cell
- **WHEN** the matrix is checked for Dart
- **THEN** it requires no `feature-completeness` cell, and Dart has two clean cases

#### Scenario: Existing breadth suites
- **WHEN** `breadth` or `breadth-validated` is validated
- **THEN** the ten-lens matrix applies unchanged and a `feature-completeness` entry in either fails validation

#### Scenario: A gap the compiler would catch
- **WHEN** a candidate site is a construct the language checks for exhaustiveness, such as a Rust `match` without a wildcard
- **THEN** it is not used as a target, because the changed revision would not build
