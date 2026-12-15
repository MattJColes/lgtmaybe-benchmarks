## Why

Canonical runs pin lgtmaybe's review filters off, so the leaderboard scores each lens's own output. The filters' cost and benefit per lens still need measuring before their defaults can be judged. A paired diagnostic run measures them badly: the second run repeats every model call, which costs as much as the first and adds run-to-run noise on top of the filter's effect.

Both filters act after reflection and read only two values that every stored finding already records: `confidence` and `broad`. Applying them offline to an unfiltered run gives the filtered result for the same model output, at no cost.

## What Changes

- New `bench replay-filters --run <raw.json>` command. It applies lgtmaybe's confidence floor (`--min-confidence`, default 5) and broad-finding drop (`--keep-broad-findings` turns it off) to one stored run, scores the run both ways with the leaderboard's scorer, and prints JSON: recall, precision, false positives, clean pass rate and per-lens recall, unfiltered and filtered, plus the dropped findings counted by filter, category and classification.
- It refuses a run that was already filtered or did not complete.
- The scorer's per-finding classification becomes a function the replay can call. Scores do not change.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `benchmark-scoring-reporting`: offline replay of lgtmaybe's review filters on a stored run.

## Impact

New `replay.py`, a CLI subcommand, a refactor of classification in `scoring.py`, a small helper in `reporting.py`, tests and the README. Raw results and generated reports are unchanged. No model call or runtime dependency is added.
