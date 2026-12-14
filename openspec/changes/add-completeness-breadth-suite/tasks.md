## 1. Lens and matrix rules

- [ ] 1.1 Add `feature-completeness` to `LENSES`, keep the ten-lens set as `MATRIX_LENSES`, and replace the hard-coded breadth checks in `validate_breadth_matrix` and `runner.py` with a per-suite matrix table; verify with tests that `breadth` and `breadth-validated` still validate with identical `MatrixCoverage`, and that a `feature-completeness` entry in either fails
- [ ] 1.2 Add the `breadth-feature-completeness` matrix row (39 cases, five per core language, Dart with two clean, six feature-completeness cells, 76 cells); verify with tests on a synthetic suite that a missing feature-completeness cell, a second one, or a Dart feature-completeness cell each fail

## 2. Sibling-site validation

- [ ] 2.1 Validate `feature-completeness` entries (file byte-identical in `base/` and `changed/`, `feature_completeness.member_file` and `feature_completeness.member` present, the member added in the changed revision only); verify with tests for each scenario under "Sibling-site feature-completeness targets"
- [ ] 2.2 Count sibling spellings in the target file against the three-quarters bar, with the spelling expansion as a named constant set; verify with table-driven tests including kebab `us-east` for `UsEast` and a string-value spelling

## 3. Cases

- [ ] 3.1 Add `python-feature-completeness-gap-v1` per design D4 with build metadata and runnable tests; verify `python -m compileall` and its tests pass on both revisions, and that corpus validation accepts it
- [ ] 3.2 Add `typescript-feature-completeness-gap-v1`; verify `tsc --noEmit` passes on both revisions and validation accepts it
- [ ] 3.3 Add `javascript-feature-completeness-gap-v1`; verify `node --check` and its tests pass on both revisions and validation accepts it
- [ ] 3.4 Add `go-feature-completeness-gap-v1`; verify `go build ./...` and `go vet` pass on both revisions and validation accepts it
- [ ] 3.5 Add `java-feature-completeness-gap-v1`; verify `javac` compiles both revisions and validation accepts it
- [ ] 3.6 Add `rust-feature-completeness-gap-v1`; verify `cargo build` passes with no warnings on both revisions and validation accepts it
- [ ] 3.7 Add `dart-feature-completeness-clean-v1` with its `clean_trap`; verify `dart analyze` passes on both revisions and validation accepts it as clean
- [ ] 3.8 Add `corpus/suites/breadth-feature-completeness.json` listing the 32 `breadth-validated` cases then the seven new ones; verify `validate_breadth_matrix` returns 76 cells and the `breadth-validated` manifest is byte-unchanged
- [ ] 3.9 Review every changed line of the seven cases for uncatalogued problems, and confirm each trap's correctness is stated in the diff itself (a comment or the commit message); record the review in the case's `case.json` notes

## 4. Runner and profile

- [ ] 4.1 Add `feature_completeness` to `ResolvedProfile`, overrides and CLI (`--feature-completeness/--no-feature-completeness`); verify with tests that an override yields `diagnostic-custom-v1` and the canonical profile records it as on
- [ ] 4.2 Pass the flag only when `--feature-completeness` appears in `review --help-all`, and record `"unsupported"` otherwise; verify with tests that stub the help probe for both cases and check the built command and stored configuration
- [ ] 4.3 Fail before any model call when the suite has a feature-completeness target and the release lacks the option; verify with a test that no subprocess review is started and no raw file is written

## 5. Reporting

- [ ] 5.1 Add the `breadth-feature-completeness` section with its empty state, ranked only with its own runs; verify with report tests that the README and RESULTS keep the `breadth-validated` table byte-identical and show the new empty state
- [ ] 5.2 Show the `feature-completeness` lens in per-lens output beside the unchanged call-completeness column; verify with a report test that both appear and neither label is bare "completeness" for the lens
- [ ] 5.3 Document the suite, its cases and the Dart exception in README prose (outside the generated markers) and note in AGENTS.md that breadth now has two current suites ranked separately; verify the README generator test still passes

## 6. Rollout after the lgtmaybe release

- [ ] 6.1 With the first lgtmaybe release that ships the lens, run each new case once (`--case <name> --repeats 1`) on one canonical model; verify from the audit trace that the feature-completeness lens ran and its evidence named the target and trap sites, and fix any case where it did not with a versioned replacement
- [ ] 6.2 Run `breadth-feature-completeness` with `canonical-breadth` on the leaderboard models, then make it the CLI default suite; verify `uv run bench report` ranks the runs in the new section and `breadth-validated` rankings are unchanged

## 7. Verification

- [ ] 7.1 Run pytest, ruff and mypy through `uv`; verify all pass
