## 1. Tests

- [x] 1.1 Write failing tests in `tests/test_replay.py`: the filter rule (floor, unscored, feature-completeness minimum, broad exemptions, confidence before broad); replay on a suite-scored and a legacy-scored run reports unfiltered and filtered metrics and dropped counts by filter, category and classification; already filtered or incomplete runs are refused; the CLI prints JSON. Verify they fail for the expected reason

## 2. Implementation

- [x] 2.1 Extract per-finding classification from `score_suite` and `score_case` with no change in scores
- [x] 2.2 Add `replay.py`, the stored-adjudication helper and the `replay-filters` subcommand; verify 1.1 passes

## 3. Docs

- [x] 3.1 Document the replay and its ponytail caveat in the README, and confirm `uv run bench report` leaves generated output byte-identical

## 4. Integration Checks

- [x] 4.1 Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run mypy src`; confirm a clean result
- [x] 4.2 Run `npx -y @fission-ai/openspec@latest validate add-filter-replay --strict`; confirm it passes
