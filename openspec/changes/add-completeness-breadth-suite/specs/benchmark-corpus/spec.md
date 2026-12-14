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

### Requirement: Sibling-site feature-completeness entries
A `feature-completeness` entry SHALL name a file that is byte-identical in `base/` and `changed/`. Its case SHALL declare the member file, the added member and at least three siblings. The changed member file SHALL add the member, and the named file SHALL name at least three quarters of the siblings, and never fewer than three, in some spelling, but no spelling of the member.

#### Scenario: Valid sibling-site target
- **WHEN** a case adds `ZAI` to a five-member enum and catalogues an unchanged factory map naming all five siblings
- **THEN** corpus validation accepts the entry

#### Scenario: Target on a changed file
- **WHEN** a `feature-completeness` entry names a file that differs between `base/` and `changed/`
- **THEN** corpus validation fails before any model call

#### Scenario: Site that already names the member
- **WHEN** the named file contains the member in any spelling, such as `ap-north` for `ApNorth`
- **THEN** corpus validation fails before any model call

#### Scenario: Too few siblings
- **WHEN** the named file names fewer than three quarters of the declared siblings
- **THEN** corpus validation fails before any model call

### Requirement: Feature-completeness breadth cases
`breadth-validated-v2` SHALL append to its existing cases one feature-completeness gap case each for Python, TypeScript, JavaScript, Go, Java and Rust, and one clean Dart case. Each gap case SHALL have exactly one `feature-completeness` target and at least one forbidden trap on a sibling site whose default branch is right for the new member. Both revisions SHALL build or parse with the language's normal tooling.

#### Scenario: Validate the v2 matrix
- **WHEN** `breadth-validated-v2` is validated
- **THEN** it has 53 cases and 83 language/lens cells, each core language has seven cases, and each has two clean cases except Dart, which has three

#### Scenario: Dart has no feature-completeness cell
- **WHEN** the v2 matrix is checked for Dart
- **THEN** it requires no `feature-completeness` cell, and a Dart `feature-completeness` target fails validation

#### Scenario: Older breadth suites
- **WHEN** `breadth` or `breadth-validated` is validated
- **THEN** the ten-lens matrix applies unchanged and a `feature-completeness` entry in either fails validation

#### Scenario: A gap the compiler would catch
- **WHEN** a candidate site is a construct the language checks for exhaustiveness, such as a Rust `match` without a wildcard
- **THEN** it is not used as a target, because the changed revision would not build
