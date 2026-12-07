## Context

`call_completeness()` counts every finding-producing call. lgtmaybe stores each recovery attempt (lower-effort retry, split batch) as a separate call with the lens `label` of the attempt it recovers, so one recovered lens contributes one or more failures and one success.

## Goals / Non-Goals

**Goals:**

- Score a run by whether each lens returned findings, after lgtmaybe's own recovery.
- Keep the cost of looping visible without letting it scale the score.
- Keep the legacy stderr fallback and the unmeasured-is-not-complete rule.

**Non-Goals:**

- Change recall, precision, matching, or the F0.5 formula.
- Re-derive or edit any raw result.
- Penalise wall time or truncation in the score.

## Decisions

**A lens is complete when any of its calls returned findings.** Grouping is per observation and by `label`, using the same non-finding-stage filter as before, so reflection, triage, and repair stages stay excluded. A lens whose every call failed still counts as failed, which keeps the factor's original purpose: a run whose lenses mostly failed is not scored on the survivors.

**Lenses are summed, not averaged per observation.** Completeness is complete lenses over lenses across the repeat, matching how the call measure pooled calls. Observations with more lenses weigh more, as they did before.

**One call source feeds both measures.** A single helper yields `(label, returned findings)` pairs from `calls`, or from stderr `provider call` lines when `calls` is absent. Both measures read it, so the fallback behaves identically for each.

**`completeness` keeps its name and now means lens completeness; the old measure is `call_completeness`.** Every report label, dashboard key, and README sentence that says `completeness` describes the score factor, so the factor keeps that name. The retained measure is added as `call_completeness` in dashboard metrics beside `truncations` and `wall_seconds`, as a `call completeness` column in the `RESULTS.md` all-runs table and the dashboard table, and in `bench compare`. The README leaderboards keep one completeness column, because the spec keeps timing-like diagnostics out of comparison tables.

## Risks / Trade-offs

- A model that loops but eventually recovers now ranks closer to one that never loops → the loop's cost stays visible as call completeness, truncations, and wall time.
- Two calls with the same label in one observation that review different files would be merged into one lens → lgtmaybe splits a batch only to recover it, so a lens label still names one unit of review coverage per observation.
