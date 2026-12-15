## 1. Tests

- [x] 1.1 Write failing tests in `tests/test_runner.py`: canonical profiles pin `min_confidence` 0 and keep broad findings; the CLI overrides make a diagnostic run; a release listing both options gets `--min-confidence 0 --keep-broad-findings`; an older release omits them and records `unsupported`; a non-default filter on an older release fails before any model call. Verify they fail for the expected reason
- [x] 1.2 Write a failing `tests/test_reporting.py` test: the settings summary names changed filters and nothing for canonical or unsupported values, and a paired diagnostic comparison accepts one changed filter

## 2. Implementation

- [x] 2.1 Add the profile fields, overrides and CLI flags
- [x] 2.2 Probe, pass and record each setting in the runner, and fail early on an unsupported non-default value
- [x] 2.3 Name changed filters in the settings summary and accept them in diagnostic comparisons; verify 1.1 and 1.2 pass

## 3. Docs

- [x] 3.1 Document the pinned filters and the diagnostic pair in the README, and confirm `uv run bench report` leaves generated output byte-identical

## 4. Integration Checks

- [x] 4.1 Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run mypy src`; confirm a clean result
- [x] 4.2 Run `npx -y @fission-ai/openspec@latest validate pin-review-filters --strict`; confirm it passes
