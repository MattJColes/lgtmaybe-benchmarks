## MODIFIED Requirements

### Requirement: Deterministic expected and forbidden matching
A finding SHALL match a catalogued entry only when its file agrees, its line is within three lines of the catalogue line or of any of the entry's optional alternate lines, one keyword occurs case-insensitively in the finding title or body, and any minimum severity is met using `info < low < medium < high < critical`. The line window SHALL be a named constant. An entry without alternate lines SHALL match exactly as one with only its catalogue line.

#### Scenario: Match an expected finding
- **WHEN** a finding is within the line window, contains an expected keyword, and meets minimum severity
- **THEN** that expected entry counts as caught

#### Scenario: Finding outside line window
- **WHEN** a finding is four lines from the nearest catalogued entry
- **THEN** it does not match and is excluded from adjudicable precision

#### Scenario: Match at an alternate line
- **WHEN** an entry lists an alternate line and a finding within the window of that line contains an expected keyword
- **THEN** that expected entry counts as caught

#### Scenario: Keyword with insufficient severity
- **WHEN** a finding has the right line and keyword but severity below `severity_at_least`
- **THEN** it does not catch that expected entry and is classified as unexpected if otherwise adjudicable

#### Scenario: Forbidden trap fires
- **WHEN** a finding matches a forbidden entry
- **THEN** the forbidden-hit count increases and the observation is not clean

## ADDED Requirements

### Requirement: Long-horizon v2 ranking
Reports SHALL rank complete canonical `long-horizon-validated-v2` runs in their own section, separate from `long-horizon-validated`, and SHALL include their per-case context metrics in dashboard data.

#### Scenario: No v2 long-horizon run yet
- **WHEN** no complete canonical `long-horizon-validated-v2` run exists
- **THEN** README, `RESULTS.md` and dashboard data are unchanged

#### Scenario: A complete v2 long-horizon run
- **WHEN** a complete canonical `long-horizon-validated-v2` run exists
- **THEN** it appears in its own section and never in the `long-horizon-validated` ranking
