## Context

See proposal.md for why. lgtmaybe applies the confidence floor inside reflection: a kept finding with a score below `min_confidence` is dropped, an unscored one survives, and feature-completeness findings always need at least 7. It then drops findings marked `broad` unless their category is intent, spec or feature-completeness. The `--format json` output the runner stores carries each surviving finding's `confidence`, `broad` and `category`.

## Goals / Non-Goals

**Goals:**

- Measure each filter's effect per lens from runs that already exist or will run anyway, with the leaderboard's own scoring.
- Show what each filter removed, so a lens that loses real catches is visible.

**Non-Goals:**

- Storing replayed results or ranking them. The replay prints and writes nothing.
- Exact replay where the pipeline order differs (see Risks).

## Decisions

**Mirror lgtmaybe's rule, do not import it.** The benchmark invokes lgtmaybe only as an external command. The rule is a few lines: the floor with the feature-completeness minimum, unscored findings kept, and the broad exemptions. Constants name each part so a change in lgtmaybe has one place to follow.

**Score with the leaderboard's scorer and adjudications.** The replay deep-copies the run, removes the filtered findings, and scores both copies with the same functions the reports use, with the stored adjudications applied. A filtered score therefore means the same thing as a published one.

**Classify dropped findings with the scorer's own classification.** Extracting the per-finding classification from `score_suite` and `score_case` lets the replay report whether each dropped finding was a catch, a duplicate, a false positive or unadjudicated, without a second matching rule. A finding below the floor that is also broad counts under confidence, because lgtmaybe drops it there first.

**Refuse filtered or incomplete runs.** A run recorded with a non-zero `min_confidence` or with broad findings dropped has already lost what the replay would measure. Runs that record neither setting predate the filters and were unfiltered.

## Risks / Trade-offs

- [Order of filtering and arbitration] lgtmaybe applies the confidence floor before it arbitrates opposing advice. In an unfiltered run, a low-confidence finding can still remove a nearby ponytail finding that a filtered run would keep. The replay cannot restore it, so ponytail counts can be slightly low in the filtered result. → Named in the README; no other lens is affected.
- [Runs without reflection] They carry no confidence or broad flag, so the replay drops nothing. → The output shows zero drops, which is the correct answer for such a run.
