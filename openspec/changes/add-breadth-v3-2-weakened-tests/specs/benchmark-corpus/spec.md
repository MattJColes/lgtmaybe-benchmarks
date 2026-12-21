## ADDED Requirements

### Requirement: Paired weakened test cases
Breadth v3.2 SHALL extend v3.1 with one weakened-test target and one legitimate-edit control per core language. Together the targets SHALL plant a loosened assertion, a new skip, a test deleted while its code stays and an expected value rewritten under a commit that claims no behaviour change, the last on the `intent` lens.

#### Scenario: Matrix
- **WHEN** validating breadth v3.2
- **THEN** expect 93 cases, 83 language and lens cells and five clean cases per core language

#### Scenario: Rewritten expectation pair
- **WHEN** the JavaScript target and control are compared
- **THEN** their trees are identical and only the commit message states whether the behaviour changes
