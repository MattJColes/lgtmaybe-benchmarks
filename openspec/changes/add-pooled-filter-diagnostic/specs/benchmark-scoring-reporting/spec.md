## ADDED Requirements

### Requirement: Pooled filter diagnostics
With `--pooled`, filter replay SHALL count each caught target once, use the existing false positive rules and report median TP, FP, FN and F2. It SHALL calculate F2 per repeat before taking the median. Omitting the option SHALL preserve the existing JSON.

#### Scenario: A complete strict run
- **WHEN** both views cover the same planted issues in every repeat
- **THEN** each view includes the original score and completeness beside pooled counts and F2 with no completeness adjustment

#### Scenario: Uncertain denominator
- **WHEN** the suite is not strict, observations are missing or duplicated, labels differ between repeats, there are no targets, or adjudication leaves unresolved or unmatched true positives
- **THEN** replay refuses the pooled diagnostic
