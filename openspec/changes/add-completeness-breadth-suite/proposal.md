## Why

lgtmaybe is adding a feature-completeness lens (lgtmaybe change `add-completeness-lens`, PR MattJColes/lgtmaybe#937). It reports places in the repository that list a set's members one by one but not the member a pull request adds: a factory map, a parser, a docs table. Whether a model can confirm those gaps without inventing them is a model-quality question, and the breadth suite is where model quality across languages and lenses is ranked. No breadth case plants this kind of gap today, and the lens set and matrix validation are fixed at ten lenses.

## What Changes

- Add a new breadth suite, `breadth-feature-completeness`, that keeps all 32 `breadth-validated` cases unchanged and adds seven new cases, one per core language. It measures the same property as `breadth-validated` with one more lens.
- Six gap cases (Python, TypeScript, JavaScript, Go, Java, Rust) each add a member to a set and leave exactly one sibling site without it. That site is the case's one primary feature-completeness target. Each also plants a forbidden trap: a sibling site whose default branch is already right for the new member.
- One Dart case is clean. lgtmaybe's parser table has no Dart, so lgtmaybe can never show a Dart sibling site and a Dart gap would not be discoverable. The Dart case adds a member and updates every site in the diff, testing that models stay silent.
- Accept `feature-completeness` as a lens in case metadata, and let a feature-completeness target name an unchanged file. Matrix validation keeps the ten-lens rule for `breadth` and `breadth-validated`, and adds six feature-completeness cells (76 in all) for the new suite.
- Add a `feature_completeness` review switch to profiles, recorded with the other feature switches. The canonical profile keeps lgtmaybe's default, which is on. A `breadth-feature-completeness` run against an lgtmaybe release without the lens fails before any model call instead of scoring every feature-completeness cell as missed.
- Report `breadth-feature-completeness` as its own leaderboard section once it has complete canonical runs, and make it the default suite from then on. `breadth-validated` runs stay ranked in their own section. Scores never mix across the two.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-corpus`: feature-completeness targets on unchanged sibling-site files, and the `breadth-feature-completeness` suite and its matrix.
- `benchmark-execution`: the `feature_completeness` review switch and the fail-fast check for releases without it.
- `benchmark-scoring-reporting`: a separate `breadth-feature-completeness` ranking and its 76-cell balanced recall.

## Impact

New corpus cases and suite manifest; `corpus.py` (lens set, matrix validation, sibling-site validation), `profiles.py`, `runner.py`, `cli.py` and `reporting.py`; tests; README and generated reports. Published cases, manifests and raw results stay unchanged. No new runtime dependency. Paid canonical runs need an lgtmaybe release that ships the lens, so the suite stays out of the default and out of the README until then.
