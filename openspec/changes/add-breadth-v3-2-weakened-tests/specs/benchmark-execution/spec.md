## ADDED Requirements

### Requirement: Suites name their oldest measurable release
A run of a suite whose cases need a newer lgtmaybe SHALL fail before any model call when the installed release is older, naming the suite, the release it needs and what that release added. `breadth-validated-v3.1` and `long-horizon-validated-v4.1` SHALL need 4.2.0; `breadth-validated-v3.2` SHALL need 4.9.0.

#### Scenario: Running v3.2 on the release before the patterns
- **WHEN** a user runs `breadth-validated-v3.2` with lgtmaybe 4.8.1
- **THEN** the run fails naming 4.9.0, no raw result is written and no review runs
