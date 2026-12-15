## 1. Matrix

- [x] 1.1 Write failing tests in `tests/test_corpus.py`: `breadth-validated-v3` has the v2 shape; its manifest is v2's with the 28 hardened replacements; it validates to 83 cells and 17 clean cases; every new case has independent targets and at least one decoy that matches no target
- [x] 1.2 Register `breadth-validated-v3` in `BREADTH_SHAPES` and add `corpus/suites/breadth-validated-v3.json`

## 2. Cases

- [x] 2.1 Add the four Python cases and verify each defect and decoy by running the code
- [x] 2.2 Port them to TypeScript, JavaScript, Rust, Dart, Java and Go; verify with each installed toolchain

## 3. Review Fixes

- [x] 3.1 Add `spans` to every new target and decoy, lower the security, intent and performance floors to `low`, and widen keywords to the missed phrasings; extend the independence test to span lines
- [x] 3.2 Put `discount_for` in the efficiency diff; replace the nested-if complexity and one-use-factory ponytail targets with a diverging duplicated ladder and a one-entry strategy registry
- [x] 3.3 Replace the append-and-first-match architecture target with a storage error translated in the domain service
- [x] 3.4 Align the ports (page-size bound, percent validation, explicit unknown SKU, SDK deprecations) and remove unplanted defects near targets
- [x] 3.5 Add genuinely clean `-clean-context-v3` replacements for the seven core languages and GitHub Actions and swap them into the manifest
- [x] 3.6 Build and run every base and changed tree and its tests in all seven languages, demonstrate each bug and decoy, and confirm `uv run bench report` leaves README.md, RESULTS.md and dashboard/ unchanged

## 4. Integration Checks

- [x] 4.1 Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `uv run mypy src tests`
