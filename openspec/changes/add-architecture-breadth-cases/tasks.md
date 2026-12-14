## 1. Lens Catalogue and Matrix Validation

- [x] 1.1 Write failing tests in `tests/test_corpus.py`: `architecture` is an accepted lens; `breadth-validated` still validates to 70 cells with no architecture cell; a synthetic `breadth-validated-v2` with a missing or duplicate architecture cell is rejected; verify they fail for the expected reason
- [x] 1.2 Add `architecture` to `corpus.LENSES` and drive `validate_breadth_matrix` from a per-suite shape table; verify 1.1 passes and `uv run pytest tests/test_corpus.py` is green

## 2. Cases

- [x] 2.1 Add the seven `<language>-architecture-v1` cases from design.md with `case.json`, `base/` and `changed/`; verify `discover_cases` loads them and each compiles where a toolchain exists here
- [x] 2.2 Add the seven `<language>-design-clean-v1` cases with a documented `clean_trap` and forbidden architecture claims; verify they load and compile the same way
- [x] 2.3 Add `corpus/suites/breadth-validated-v2.json` (the 32 published cases then the 14 new ones) and a test that it validates to 77 cells, 16 clean cases and independent targets

## 3. Reporting

- [x] 3.1 Write failing `tests/test_reporting.py` tests: with no v2 run, rendered results are unchanged; a complete canonical v2 run gets its own section with an architecture column and is never ranked with `breadth-validated`; the dashboard data includes the v2 suite
- [x] 3.2 Add the v2 suite constant, section and dashboard handling; verify 3.1 passes and `uv run bench report` leaves `README.md`, `RESULTS.md` and the dashboard byte-identical

## 4. Integration Checks

- [x] 4.1 Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run mypy src`; confirm a clean result
- [x] 4.2 Run `npx -y @fission-ai/openspec@latest validate add-architecture-breadth-cases --strict`; confirm it passes

## Workflow follow-up

- Once an lgtmaybe release ships the architecture lens, run `breadth-validated-v2` with `canonical-breadth`. `add-completeness-breadth-suite` makes it the default suite and owns its final shape.
- Carried from the archived `add-completeness-breadth-suite` (tasks 6.1 and 6.2). Once an lgtmaybe release ships the feature-completeness lens (lgtmaybe change `add-completeness-lens`), first run each of the seven `*-feature-completeness-*-v1` cases once (`--case <name> --repeats 1`) on one canonical model. Confirm from the audit trace that the lens ran and its evidence named the target and trap sites, and fix any case where it did not with a versioned replacement. Only then run `breadth-validated-v2` on the leaderboard models.
- `dart analyze --fatal-infos` (Dart 3.14.3) passed on both revisions of the two Dart cases, run during `add-completeness-breadth-suite`.
