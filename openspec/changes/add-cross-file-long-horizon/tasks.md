## 1. Generator

- [x] 1.1 Write failing tests: five cases and the manifest are generated deterministically; each defect case has eight targets whose lines carry their markers; producer and consumer sit in different modules and their distance grows with case size; every generated module compiles and imports; each planted bug misbehaves when run and each decoy behaves correctly; the clean case has no targets; the committed corpus matches the generator
- [x] 1.2 Implement the generator and script, generate the corpus and manifest; verify 1.1 passes

## 2. Reporting

- [x] 2.1 Write a failing reporting test: a complete canonical `long-horizon-validated-v3` run gets its own section
- [x] 2.2 Add the suite constant and label; verify 2.1 passes and `uv run bench report` leaves published output unchanged

## 3. Docs and checks

- [x] 3.1 Add the suite to the README and point the long-horizon run command at it
- [x] 3.2 Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run mypy src tests`
