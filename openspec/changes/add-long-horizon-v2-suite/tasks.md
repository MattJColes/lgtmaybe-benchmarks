## 1. Alternate Lines

- [x] 1.1 Write failing tests in `tests/test_scoring.py`: a finding near an alternate line matches; one outside every window does not; an entry without the field matches exactly as before; invalid alternate lines are rejected when parsed. Verify they fail for the expected reason
- [x] 1.2 Add `alternate_lines` to `CatalogEntry`, its parsing and `_near`, and reject alternate lines outside the file in `discover_cases`; verify 1.1 passes

## 2. Cases and Suite

- [x] 2.1 Write failing tests in `tests/test_corpus.py`: `long-horizon-validated-v2` lists the four `-v3` cases and the clean `-v2` case; each `-v3` case only appends keywords and alternate lines; paraphrased and offset findings from published runs match in `-v3` and not `-v2`; every keyword keeps its target independent on every catalogued line; `long-horizon-validated` is unchanged
- [x] 2.2 Add the four `-v3` cases and `corpus/suites/long-horizon-validated-v2.json`; verify 2.1 passes

## 3. Reporting

- [x] 3.1 Write failing `tests/test_reporting.py` tests: a complete canonical `long-horizon-validated-v2` run gets its own section and dashboard context metrics, and is never ranked with `long-horizon-validated`
- [x] 3.2 Add the suite constant and section; verify 3.1 passes and `uv run bench report` leaves `README.md`, `RESULTS.md` and the dashboard byte-identical apart from hand-written README text

## 4. Docs

- [x] 4.1 Add the suite to the README suite table and point the long-horizon run command at it

## 5. Integration Checks

- [x] 5.1 Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run mypy src`; confirm a clean result
- [x] 5.2 Run `npx -y @fission-ai/openspec@latest validate add-long-horizon-v2-suite --strict`; confirm it passes
