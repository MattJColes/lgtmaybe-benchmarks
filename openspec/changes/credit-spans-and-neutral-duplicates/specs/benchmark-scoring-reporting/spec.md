## MODIFIED Requirements

### Requirement: Deterministic expected and forbidden matching
A finding SHALL match a catalogued entry only when it is near the entry, one keyword occurs case-insensitively in the finding title or body, and any minimum severity is met using `info < low < medium < high < critical`. A finding SHALL be near an entry when its file agrees and its line is within three lines of the catalogue line or an alternate line, or when its file and line fall inside one of the entry's inclusive `spans`, which may name other files. The line window SHALL be a named constant.

#### Scenario: Match an expected finding
- **WHEN** a finding is within the line window, contains an expected keyword, and meets minimum severity
- **THEN** that expected entry counts as caught

#### Scenario: Finding outside line window
- **WHEN** a finding is four lines from the nearest catalogued entry and outside every span
- **THEN** it does not match and is excluded from adjudicable precision

#### Scenario: Finding inside a span in another file
- **WHEN** a finding contains an expected keyword and lies inside a span that names a file other than the entry's
- **THEN** that expected entry counts as caught

#### Scenario: Keyword with insufficient severity
- **WHEN** a finding has the right line and keyword but severity below `severity_at_least`
- **THEN** it does not catch that expected entry and is classified as unexpected if otherwise adjudicable

#### Scenario: Forbidden trap fires
- **WHEN** a finding matches a forbidden entry
- **THEN** the forbidden-hit count increases and the observation is not clean

### Requirement: False-positive classification and coverage
Automated scoring SHALL classify expected matches as true positives, forbidden matches as forbidden false positives, every final finding on a verified-clean case as a clean-case false positive, and unmatched findings within the catalogue line window as unexpected-near false positives. Other findings SHALL remain unadjudicated until an append-only adjudication classifies them. Duplicate findings SHALL be reported separately. In `long-horizon-validated-v3` and `breadth-validated-v3` a duplicate SHALL count in neither precision term; in every other suite it SHALL count as a false positive unless an adjudication marks the case evidence invalid.

#### Scenario: Flag a plausible clean-case guess
- **WHEN** a final finding is emitted for a verified-clean case
- **THEN** clean-case false positives increase and the case does not pass cleanly

#### Scenario: Leave a distant discovery unresolved
- **WHEN** a final finding is outside every expected and forbidden line window on a defect-bearing case
- **THEN** it increases the unadjudicated count without silently changing true positives or false positives

#### Scenario: Apply a later adjudication
- **WHEN** an append-only event classifies an unadjudicated finding
- **THEN** regenerated precision and false-positive metrics use the latest valid classification and retain the prior history

#### Scenario: Neutral duplicate in a newer suite
- **WHEN** a run on `long-horizon-validated-v3` reports a second finding that matches an already-caught defect
- **THEN** the duplicate count increases and precision is unchanged
