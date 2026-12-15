## Context

See proposal.md for why. Each raw observation stores its case's ground truth at run time, so a corpus edit never changes a published score, but a scorer change applies to every stored run. `_near` compares a finding's line with one catalogued line. The long-horizon cases come from `context_generator.py`, a one-shot builder for the original `-v1` cases; the `-v2` cases are its output under new names.

## Goals / Non-Goals

**Goals:**

- Credit correct long-horizon findings that use other words or sit on a line that is part of the same defect.
- Leave every published score, case and report unchanged.
- Never lose a match the `-v2` truth made.

**Non-Goals:**

- Widening `LINE_WINDOW`. It applies to every target, so it would let neighbouring defects claim each other.
- Changing the generator. The `-v3` cases are copies, so their trees cannot drift from the published ones.
- The `sql-injection` target's near misses. They are about the docstring and the missing status filter, not the injection.

## Decisions

**`alternate_lines` on the entry, not a per-entry window.** Each alternate line names a line that is part of the defect, such as a declaration or a call the fix changes. A wider window would also cover lines that are not. The field is optional and defaults to none, so stored truth without it matches exactly as before. Corpus validation rejects an alternate line outside the file, equal to the main line, or repeated.

**Appended keywords and alternate lines:**

| target | appended keywords | alternate lines |
|---|---|---|
| off-by-one-skip | `the first`, `first entry`, `index 0`, `at 0`, `dropp` | none |
| mutable-default-argument | `share`, `fresh`, `none as the default`, `default list`, `copy the event` | none |
| quadratic-membership-scan | none | the `seen` declaration (line − 4) |
| nested-routing-loops | `hoist`, `carrier loop`, `outer loop`, `invariant` | the `def` line (line − 6) |
| misleading-constant-time-docstring | none | the docstring's closing line (line + 3), whose window covers the `sorted(...)` call but not the `return` line |

The nested-routing keywords treat "hoist the zone/weight count out of the carrier loop" as the planted defect. The case plants two carrier-invariant inner loops inside the carrier loop, and hoisting them out removes that nesting, so the finding names the same code and the same fix in performance terms.

**Offline check against published evidence.** These figures are evidence for the decision only. They are not published and do not change any leaderboard. Scoring the 58 published `long-horizon-validated` runs with the `-v3` truth showed no target losing a catch; the per-target gains are recorded in the pull request.

**Keep targets independent.** Every keyword of a `-v3` target, used as a finding title on the target's line or any alternate line, must match that target and no other.

**A new suite ID.** `long-horizon-validated` has 58 published runs, so its membership is immutable. The new suite follows the `breadth-validated-v2` naming precedent. Its section sits above the published long-horizon section and appears only once it has a complete canonical run.

## Risks / Trade-offs

- [An alternate line lets a finding about another issue claim the target] → The keyword check still applies, and the independence test rejects any keyword that matches another target on any catalogued line.
- [Scores on the new suite are not comparable with `long-horizon-validated`] → They are ranked in separate sections.
