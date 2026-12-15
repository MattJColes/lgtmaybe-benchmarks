## Context

`scoring._matches` accepts a finding when its file matches, its line is within `LINE_WINDOW` (3) of the catalogued line, its severity meets `severity_at_least`, and its title or body contains any keyword, compared case-insensitively as a substring. Each raw observation stores the case's ground truth at run time, so changing a corpus file never changes a published score. `breadth-validated-v2` has no raw run.

## Goals / Non-Goals

**Goals:**

- Credit correct findings that describe a target in words its keywords miss.
- Keep every published suite, case and score unchanged.
- Never lose a match that the `-v2` keywords made.

**Non-Goals:**

- Changing the scorer, the line window or severity bars. The Actions target misses at `high` because its bar is `critical`; that is a severity decision, not a wording one.
- Long-horizon cases. They are not in `breadth-validated-v2` and need their own suite decision.
- Adjudicating published runs. The repository forbids reclassifying them.

## Decisions

**Append keywords; never remove or reorder.** A superset guarantees the `-v3` case credits everything the `-v2` case did. The appended keywords come from the titles of near-miss findings in the published runs:

| target | appended keywords |
|---|---|
| first report row is dropped | `dropp`, `all rows`, `first one`, `slicing off`, `drop the first` |
| weak test misses lost report rows | `row-content`, `weaken`, `exact rows`, `actual rows`, `returned rows`, `rows returned`, `rendered rows`, `row preservation`, `truthiness`, `return value` |
| per-item repository lookup | `batch`, `load_many`, `each item individually`, `per id`, `per-id` |
| nested eligibility checks | `nested`, `flatten`, `one condition`, `single condition` |
| fetch user breaks compatibility promise | `compatib`, `callers`, `signature` |

**Offline check against published evidence.** Scoring the 44 published `breadth-validated` runs with the `-v3` truth raised pooled recall from 75.2% to 83.3% and the share of findings credited from 76.1% to 84.3%. No target lost a catch. Some credit moved to an earlier finding in the same review, which leaves recall unchanged. A sample of new matches that rely on body text alone found most were the planted bug. The exception was five null-guard findings whose bodies mention `load_many`; the existing `loadmany` keyword already matches bodies the same way, so this keeps the matcher consistent. These figures are evidence for the decision only: they are not published and do not change any leaderboard.

**Keep targets independent.** Every keyword of a `-v3` target, used as a finding title at that target's line, must match only that target. This extends the existing first-keyword check to all keywords.

**Replace in place in the v2 manifest.** Each `-v3` case takes its predecessor's position, so the matrix, case order and the cases appended for architecture and feature completeness are unchanged.

## Risks / Trade-offs

- [Broader keywords credit a finding about a different issue] → Keywords are phrases taken from real near-miss titles, the line window still applies, and the independence test rejects keywords that cross targets.
- [`breadth-validated-v2` numbers are not comparable to `breadth-validated`] → They never were: the suites are ranked separately.
