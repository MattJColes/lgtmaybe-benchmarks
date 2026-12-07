## 1. Behavioural coverage

- [x] 1.1 Write a failing test for `canonical-long-horizon` resolving to three repeats at profile schema version 2 with every other setting unchanged, and update the override test so a one-repeat override is the diagnostic case.
- [x] 1.2 Write reporting tests: a three-repeat long-horizon run reports the median score with a [min–max] range and median recall and precision; a one-repeat run is still listed and marked `(1 run)`; ranking uses the median rather than the best repeat; the all-runs table and dashboard carry the range and the marker.

## 2. Profile and reporting

- [x] 2.1 Set `canonical-long-horizon` to three repeats and schema version 2.
- [x] 2.2 Add a score label that reuses `_range` and marks one repeat, and apply it to the long-horizon leaderboard, the `RESULTS.md` all-runs table and the dashboard; carry `score_min`, `score_max` and `repeats` into dashboard data.
- [x] 2.3 Update the README profile, run-command and suite text for three repeats and the median, and describe the generated leaderboard ranking.

## 3. Regeneration and verification

- [x] 3.1 Run pytest, ruff lint and mypy in the project virtual environment, with no new mypy errors over main.
- [x] 3.2 Regenerate README.md, RESULTS.md and the dashboard with `uv run bench report`, confirm `results/raw/` is untouched, and confirm the leaderboards hold the same models with identical metrics and only the `(1 run)` marker added.
