## ADDED Requirements

### Requirement: Long-horizon v4 suite
The corpus SHALL provide `long-horizon-validated-v4`: four defect-bearing Python cases of about 750, 1,600, 2,500 and 4,800 changed lines, and one clean case. Each defect-bearing case SHALL plant eight bugs, no bug SHALL appear in more than one case, and each bug SHALL need at least three separate places in the diff read together. Every case SHALL include decoys that look defective but are correct.

#### Scenario: A bug needs its whole chain
- **WHEN** a reviewer reads any two of a planted bug's places without the others
- **THEN** the defect is not evident

#### Scenario: Planted code misbehaves and decoys do not
- **WHEN** the tests run each planted bug and each decoy
- **THEN** the bug produces its documented wrong result and the decoy behaves as documented

### Requirement: Long-horizon v4 bugs are visible to the reviewer
Every place a planted bug depends on SHALL be in the changed hunks or their supplied context, and all of them SHALL fall in the same lgtmaybe review batch under the canonical profile. Each case SHALL change no more than 50 files.

#### Scenario: A case spans several batches
- **WHEN** lgtmaybe splits a case into more than one batch
- **THEN** all places of each planted bug are in one of those batches

### Requirement: Checks before a long-horizon suite is published
From `long-horizon-validated-v4` on, a long-horizon suite SHALL have at least one complete trial run before any result is published. Trial results SHALL be stored outside `results/raw/` and never reported. Trial findings SHALL be reviewed for unplanted defects, for correct findings the matcher rejected and for wrong findings it credited.

#### Scenario: The trial finds an unplanted defect
- **WHEN** a trial finding describes a real defect that was not planted
- **THEN** the case is corrected before the suite is published

### Requirement: Long-horizon v4 pass mark
The v4 leaderboard SHALL show whether each model handles large pull requests: its median recall across repeats is at least 75% in every case with planted bugs. The pass mark SHALL NOT change a score or rank.

#### Scenario: A model misses too much at one size
- **WHEN** a model finds 8 of 8 bugs in three cases and 5 of 8 in the fourth
- **THEN** the leaderboard shows that it does not handle large pull requests
