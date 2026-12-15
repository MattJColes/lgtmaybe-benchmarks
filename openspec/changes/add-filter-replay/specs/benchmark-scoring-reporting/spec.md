## ADDED Requirements

### Requirement: Review filter replay
The benchmark SHALL replay lgtmaybe's review filters offline on one stored unfiltered run and report its scores unfiltered and filtered. The replay SHALL drop a finding whose recorded `confidence` is below the floor, keep unscored findings, hold feature-completeness findings to a floor of at least 7, and drop findings marked `broad` outside intent, spec and feature-completeness. It SHALL score both versions with the leaderboard's scorer and stored adjudications, and write nothing.

#### Scenario: Replaying both filters
- **WHEN** a user runs `bench replay-filters --run <raw.json>` on a complete unfiltered run
- **THEN** it prints recall, precision, false positives, clean pass rate and per-lens recall for the run unfiltered and with `min_confidence` 5 and broad findings dropped, and the dropped findings counted by filter, category and classification

#### Scenario: One filter at a time
- **WHEN** a user passes `--min-confidence 0` or `--keep-broad-findings`
- **THEN** that filter drops nothing and the report shows the other filter's effect alone

#### Scenario: An already filtered run
- **WHEN** the run recorded a non-zero `min_confidence` or dropped broad findings, or did not complete
- **THEN** the command fails with a message naming why, and prints no scores
