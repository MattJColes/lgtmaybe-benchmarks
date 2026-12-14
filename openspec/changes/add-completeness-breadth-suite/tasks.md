## 1. Lens and matrix rules

- [x] 1.1 Add `feature-completeness` to `LENSES` and keep it out of `TEN_LENSES`; verify with tests that `breadth` and `breadth-validated` still validate with identical `MatrixCoverage`, and that a `feature-completeness` entry in either fails
- [x] 1.2 Add `clean_overrides` and `exempt_cells` to `BreadthShape` and set v2 to 53 cases, seven per language, two clean (Dart three), Dart feature-completeness exempt; verify with synthetic-suite tests that a missing feature-completeness cell, a duplicate one, or a Dart one each fail
- [x] 1.3 Make the runner validate every suite in `BREADTH_SHAPES`; verify with a test that a malformed v2 manifest fails before any review starts

## 2. Sibling-site validation

- [x] 2.1 Validate `feature-completeness` entries in discovery (byte-identical file, declared member file, member and siblings, member added only in the changed revision); verify with tests for each scenario under "Sibling-site feature-completeness entries"
- [x] 2.2 Count sibling spellings in the target file against the three-quarters bar, with spellings derived from the name's words; verify with table-driven tests including kebab `ap-north` for `ApNorth`, SCREAMING and camel spellings, and no match inside a longer identifier

## 3. Cases

- [x] 3.1 Add `python-feature-completeness-gap-v1` per design D4; verify `python -m compileall` passes on both revisions and discovery accepts it
- [x] 3.2 Add `typescript-feature-completeness-gap-v1`; verify `tsc --noEmit --strict` passes on both revisions and discovery accepts it
- [x] 3.3 Add `javascript-feature-completeness-gap-v1`; verify `node --check` passes on both revisions and discovery accepts it
- [x] 3.4 Add `go-feature-completeness-gap-v1`; verify `go build ./...` and `go vet ./...` pass on both revisions and discovery accepts it
- [x] 3.5 Add `java-feature-completeness-gap-v1`; verify `javac` compiles both revisions and discovery accepts it
- [x] 3.6 Add `rust-feature-completeness-gap-v1`; verify `cargo build` passes with no warnings on both revisions and discovery accepts it
- [x] 3.7 Add `dart-feature-completeness-clean-v1` with its `clean_trap`; verify `dart analyze` passes on both revisions and discovery accepts it as clean
- [x] 3.8 Append the seven cases to `corpus/suites/breadth-validated-v2.json`; verify `validate_breadth_matrix` returns 83 cells and 17 clean core-language cases, and the `breadth` and `breadth-validated` manifests are byte-unchanged
- [x] 3.9 Review every changed line of the seven cases for uncatalogued problems, and confirm each trap's correctness is stated in the diff itself (a comment or the commit message); record the review in each case's `notes`

## 4. Runner and profile

- [x] 4.1 Add `feature_completeness` to `ResolvedProfile`, overrides and CLI (`--feature-completeness/--no-feature-completeness`); verify with tests that an override yields `diagnostic-custom-v1` and the canonical profile records it as on
- [x] 4.2 Pass the flag only when `--feature-completeness` appears in the review help, and record `"unsupported"` otherwise; verify with fake-executable tests for both cases that check the built command and stored configuration
- [x] 4.3 Fail before any raw file or model call when the selected cases hold a feature-completeness entry and the release lacks the option; verify with a test that no review starts and no raw file is written
- [x] 4.4 Default `bench run --suite` to `breadth-validated-v2`, and name `--suite breadth-validated` in the 4.3 failure; verify with parser and runner tests

## 5. Reporting

- [x] 5.1 Treat `feature_completeness` like the other review switches in the settings summary and `bench compare`, never labelling `"unsupported"` as off; verify with report tests, and that `uv run bench report` leaves README, `RESULTS.md` and the dashboard byte-identical
- [x] 5.2 Show the `feature-completeness` lens in per-lens v2 output beside the unchanged call-completeness column; verify with a report test that both appear with distinct labels
- [x] 5.3 Document the cases, the Dart exemption and the new default in README prose outside the generated markers; verify the README generator test still passes

## 6. Rollout after the lgtmaybe release

- [ ] 6.1 With the first lgtmaybe release that ships the lens, run each new case once (`--case <name> --repeats 1`) on one canonical model; verify from the audit trace that the feature-completeness lens ran and its evidence named the target and trap sites, and fix any case where it did not with a versioned replacement
- [ ] 6.2 Run `breadth-validated-v2` with `canonical-breadth` on the leaderboard models; verify `uv run bench report` ranks the runs in the v2 section and `breadth-validated` rankings are unchanged

## 7. Verification

- [x] 7.1 Run pytest, ruff and mypy through `uv`, and `openspec validate --strict` for this change and `add-architecture-breadth-cases`; verify all pass
