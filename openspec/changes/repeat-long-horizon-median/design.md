## Context

`canonical-long-horizon` resolves to `repeats=1` at `schema_version` 1. The runner already schedules any number of repeats and records `profile_schema_version` and the full `resolved_profile` in every raw result. The long-horizon leaderboard already scores each repeat through `_score_run`, aggregates with `aggregate_repeats`, renders with `_range`, and sorts by `score.median`. With one repeat the median equals the only score and `_range` prints no bracket, so the machinery has never been exercised.

Every stored long-horizon raw result (validated and historical, including those stored under `context-canonical-v1`) records one repeat and carries a `resolved_profile`.

## Goals / Non-Goals

**Goals:**

- Make three repeats the canonical long-horizon measurement.
- Rank by the median, consistent with breadth, and show the score's spread.
- Keep every published single-repeat run visible and tell readers it is noisier.

**Non-Goals:**

- Change any other long-horizon setting, the corpus, matching or the F0.5 formula.
- Merge separate raw runs of one model into a synthetic multi-run entry.
- Rewrite `results/raw/` or add an alias.
- Re-run published models.

## Decisions

**Bump `schema_version` to 2 on the existing ID rather than add a new profile ID.** The field means "generation of this profile's definition", and changing the repeat count changes what the profile resolves to, so it must advance. A new ID (for example `canonical-long-horizon-v2`) would split the leaderboard: published single-repeat runs and new three-repeat runs would need either separate tables, which empties the validated table until models are re-run, or a `PROFILE_ALIASES` entry, which AGENTS.md reserves for renames and would misdescribe a definition change as one. Breadth set the precedent when its reasoning budget changed: `canonical-breadth` kept its ID and moved from schema 1 to 2, and stored `profile_schema_version` keeps the generations distinguishable. Here the generations also stay visible in every table through the `(1 run)` marker, which the breadth change could not offer.

**Reuse the existing repeat aggregation.** The leaderboard keeps `_score_run`, `aggregate_repeats` and `_range`, and keeps sorting by `score.median`. The only new rendering is `_score_label`, which appends `(1 run)` to `_range` output when a run has one repeat. Breadth's ` provisional` suffix is the same pattern.

**Mark one repeat by observed repeats, not by profile metadata.** The label counts the repeats actually scored, so a run is marked whatever profile generation recorded it, and a later profile edit cannot change a published row.

**Each raw file stays one row.** Pooling a model's separate single-repeat runs into one median would hide which lgtmaybe version, date and server produced each draw, and would reward models that were run more often.

**The all-runs table and dashboard use the same label.** Dashboard data carries `score_min`, `score_max` and `repeats` for every scored run, so `RESULTS.md` builds the label from the same `Range`, and the dashboard renders the same text client-side. The fields are added for every suite because the code path is shared; single-repeat breadth diagnostics are marked too, which is accurate.

**Median, not mean or best run.** The maintainer chose the median: one bad repeat would drag a mean down, and the best run rewards noise and models with more runs.

## Risks / Trade-offs

- One-repeat and three-repeat runs rank in one table → each single-repeat row says `(1 run)`, and the description says those rows are noisier. The alternative (separate tables) empties the current leaderboard.
- A full long-horizon run now takes about three times as long and costs about three times as much → the README states it; the cost buys a ranking that separates models within a few points.
- A canonical run of three repeats stops at its first failed observation, so a late failure wastes more provider spend → unchanged fail-fast rule; the run is recorded `ineligible` with where and why it stopped.
