# benchmark-corpus Specification

## Purpose
TBD - created by archiving change build-lgtmaybe-bench. Update Purpose after archive.

## Requirements

### Requirement: Stable self-contained benchmark cases
The corpus SHALL store each case under `corpus/<case-name>/` with `case.json`, a clean `base/` tree, and a changed `changed/` tree. `case.json` SHALL identify the case, language or cross-cutting technology, cleanliness, default changed file, expected findings, forbidden findings, target lens, catalogued line, matching keywords, and any minimum severity. Entries MAY override the default file for multi-file cases.

#### Scenario: Load a valid case
- **WHEN** the runner loads a case whose metadata and source trees satisfy the schema
- **THEN** it can construct the clean and changed revisions without external case data

#### Scenario: Reject invalid ground truth
- **WHEN** a case references a missing file, an invalid lens, an unknown language, an out-of-range line, or an empty keyword set
- **THEN** corpus validation fails before any model call is made

### Requirement: Versioned suite membership
The corpus SHALL define named suite manifests containing an ordered set of immutable case versions. Every case in a non-legacy suite SHALL declare its programming language or cross-cutting technology, and a suite ID SHALL identify one fixed membership set.

#### Scenario: Load a named suite
- **WHEN** the runner selects a known suite ID
- **THEN** it loads exactly the ordered case versions declared by that suite

#### Scenario: Change suite membership
- **WHEN** a maintainer adds, removes, or replaces a case in a published suite
- **THEN** the maintainer creates a new suite ID rather than changing the published manifest

### Requirement: Explicitly clean cases
A case MAY declare itself clean with no expected findings. A clean case SHALL contain a valid base and changed revision, SHALL identify its language or technology, and SHALL document the plausible review trap it is intended to test.

#### Scenario: Validate a clean case
- **WHEN** corpus validation loads a case declared clean
- **THEN** it accepts an empty expected list and rejects any contradictory expected finding

#### Scenario: Model flags a clean change
- **WHEN** lgtmaybe returns a final finding for a clean case
- **THEN** the finding is eligible for clean-case false-positive scoring

### Requirement: Complete lens coverage
The `v2` suite SHALL contain Python, TypeScript, JavaScript, Rust, Dart, Java, and Go. For each language it SHALL contain exactly one primary expected finding for every one of `security`, `correctness`, `performance`, `complexity`, `tests`, `documentation`, `deprecation`, `intent`, `ponytail`, and `spec`, distributed across three defect-bearing cases, plus one clean case. It SHALL also contain four GitHub Actions or Terraform cases split between defect-bearing and clean changes, and SHALL include single-file, multi-file, spec-alignment, test-quality, and documented large-diff coverage.

#### Scenario: Validate v2 matrix coverage
- **WHEN** the `v2` suite is validated
- **THEN** all 70 language/lens cells have exactly one primary target, all seven languages have a clean case, and all required cross-cutting and size classes are represented

#### Scenario: Detect accidental weighting
- **WHEN** a case addition would give one language/lens cell a second primary target without a new suite ID
- **THEN** corpus validation fails before any model call is made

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

### Requirement: Published case immutability
Once a case contributes to a stored result, its name and contents SHALL be treated as immutable. A correction SHALL be introduced under a new versioned case name.

#### Scenario: Correct a published case
- **WHEN** maintainers discover invalid ground truth in a case already referenced by raw results
- **THEN** they add a replacement such as `<case-name>-v2` rather than editing the original case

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

### Requirement: Paired test coverage cases
Breadth v3.1 SHALL extend v3 with a weak assertion and correct control per core language and a missing branch test and covered control per core language except Dart. Long-horizon v4.1 SHALL add two independent test gaps per defect case and valid controls in its clean case.

#### Scenario: Matrix
- **WHEN** validating breadth v3.1
- **THEN** expect 79 cases and 83 language and lens cells
