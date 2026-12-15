## MODIFIED Requirements

### Requirement: False-positive classification and coverage
Automated scoring SHALL classify expected matches as true positives, forbidden matches as forbidden false positives, every final finding on a verified-clean case as a clean-case false positive, and unmatched findings within the catalogue line window as unexpected-near false positives. Duplicate findings SHALL be reported separately. In `long-horizon-validated-v3` and `breadth-validated-v3` a duplicate SHALL count in neither precision term and a finding far from every catalogued entry SHALL be an `unexpected_far` false positive; in every other suite a duplicate SHALL count as a false positive unless an adjudication marks the case evidence invalid, and other findings SHALL remain unadjudicated until an append-only adjudication classifies them. A stored adjudication SHALL override any automatic class.

#### Scenario: Flag a plausible clean-case guess
- **WHEN** a final finding is emitted for a verified-clean case
- **THEN** clean-case false positives increase and the case does not pass cleanly

#### Scenario: Leave a distant discovery unresolved
- **WHEN** a final finding is outside every expected and forbidden line window on a defect-bearing case
- **THEN** it increases the unadjudicated count without silently changing true positives or false positives

#### Scenario: Apply a later adjudication
- **WHEN** an append-only event classifies an unadjudicated finding
- **THEN** regenerated precision and false-positive metrics use the latest valid classification and retain the prior history

#### Scenario: Distant finding in a strict suite
- **WHEN** a final finding on a `breadth-validated-v3` defect-bearing case is outside every expected and forbidden line window and span
- **THEN** it counts as an `unexpected_far` false positive and the run is not provisional
