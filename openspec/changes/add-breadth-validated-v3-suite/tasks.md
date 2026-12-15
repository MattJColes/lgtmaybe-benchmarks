## 1. Matrix

- [x] 1.1 Write failing tests in `tests/test_corpus.py`: `breadth-validated-v3` has the v2 shape; its manifest is v2's with the 28 hardened replacements; it validates to 83 cells and 17 clean cases; every new case has independent targets and at least one decoy that matches no target
- [x] 1.2 Register `breadth-validated-v3` in `BREADTH_SHAPES` and add `corpus/suites/breadth-validated-v3.json`

## 2. Cases

- [x] 2.1 Add the four Python cases and verify each defect and decoy by running the code
- [x] 2.2 Port them to TypeScript, JavaScript, Rust, Dart, Java and Go; verify with each installed toolchain

## 3. Integration Checks

- [x] 3.1 Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy src tests`
