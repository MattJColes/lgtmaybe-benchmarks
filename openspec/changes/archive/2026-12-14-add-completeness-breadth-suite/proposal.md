## Why

lgtmaybe is adding a feature-completeness lens (lgtmaybe change `add-completeness-lens`, PR MattJColes/lgtmaybe#937). The lens reports files in the repository that list a set's members one by one but leave out the member a pull request adds. Examples are a factory map, a parser and a docs table. Whether a model can confirm those gaps without inventing them is a model-quality question. The breadth suite is where model quality is ranked across languages and lenses. No breadth case plants this kind of gap today.

`breadth-validated-v2` (from `add-architecture-breadth-cases`) has no stored results yet, so its manifest can still change. Adding the cases there keeps one current breadth suite instead of two.

## What Changes

- Add seven cases to `breadth-validated-v2`, one per core language. It grows from 46 to 53 cases.
- Six gap cases cover Python, TypeScript, JavaScript, Go, Java and Rust. Each adds a member to a set and leaves exactly one sibling site without it. That site is the case's one primary feature-completeness target. Each case also plants a forbidden trap: a sibling site whose default branch is already right for the new member.
- The Dart case is clean. lgtmaybe's parser table has no Dart, so lgtmaybe can never show a Dart sibling site and a Dart gap could not be discovered. The Dart case adds a member, updates every site in the diff, and tests that models stay silent.
- Accept `feature-completeness` as a lens in case metadata, and let a feature-completeness target name an unchanged file. Validation checks that the file really is a sibling site.
- The v2 matrix becomes 83 cells: the 77 it has today plus six feature-completeness cells. Each core language has seven cases, with two clean ones, except Dart, which has three clean cases and no feature-completeness cell. `breadth` and `breadth-validated` keep their ten-lens matrix.
- Add a `feature_completeness` review switch to profiles, recorded with the other feature switches. The canonical profile keeps lgtmaybe's default, which is on. A run of a suite with feature-completeness targets against an lgtmaybe release without the lens fails before any model call. Without that check, every feature-completeness cell would score as missed.
- Make `breadth-validated-v2` the CLI's default suite. Until lgtmaybe releases the feature-completeness lens, a default run fails fast with that reason, and `--suite breadth-validated` still runs today's suite.
- The runner validates the matrix of every breadth suite before running it, v2 included.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-corpus`: feature-completeness targets on unchanged sibling-site files, and the seven cases in `breadth-validated-v2` with its 83-cell matrix.
- `benchmark-execution`: the `feature_completeness` review switch, the fail-fast check for releases without it, and v2 as the default suite.
- `benchmark-scoring-reporting`: v2's balanced recall over 83 cells, and the feature-completeness lens kept distinct from call completeness.

## Impact

- New corpus cases, and seven entries appended to the `breadth-validated-v2` manifest.
- Code: `corpus.py` (lens set, matrix shapes, sibling-site validation), `profiles.py`, `runner.py`, `cli.py` and `reporting.py`, with tests.
- Docs: README prose.
- Published cases, the `breadth` and `breadth-validated` manifests and raw results stay unchanged. No new runtime dependency.
- `add-architecture-breadth-cases` described v2 with 77 cells. Its corpus scenario now states the architecture cells without a total, and this change owns v2's final shape.
