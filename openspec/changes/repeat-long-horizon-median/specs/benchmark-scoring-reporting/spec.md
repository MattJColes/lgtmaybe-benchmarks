## ADDED Requirements

### Requirement: Long-horizon median ranking
The validated and historical long-horizon leaderboards SHALL rank each complete canonical run by its median score across repeats, consistent with breadth. Each row SHALL show the median score with its [min–max] range when repeats differ, and median recall, precision and completeness. Each stored raw result SHALL remain one row; separate runs SHALL NOT be merged. A run with one scored repeat SHALL remain listed and its score SHALL be marked `(1 run)`. The `RESULTS.md` all-runs table and the dashboard SHALL show the same score label, and dashboard data SHALL carry each run's repeat count and score minimum and maximum.

#### Scenario: Three-repeat long-horizon run
- **WHEN** a canonical long-horizon run's three repeats score 100%, 0% and 55.6%
- **THEN** its row shows `55.6% [0.0–100.0%]` and median recall and precision with their ranges, and it ranks by 55.6%

#### Scenario: Single-repeat run recorded before three repeats
- **WHEN** a stored canonical long-horizon run has one repeat
- **THEN** it stays in the leaderboard, ranked by its own score, and its score reads, for example, `76.7% (1 run)`

#### Scenario: Lucky repeat
- **WHEN** one run scores 100%, 0% and 0% and another scores 55.6% once
- **THEN** the second ranks above the first, because ranking uses the median rather than the best repeat
