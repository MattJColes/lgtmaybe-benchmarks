## Why

Rescoring the published long-horizon runs against `long-horizon-validated-v2` left 708 false positives across 572 observations. About 44% of them are correct findings about real defects that the generated changes introduce by accident:

- 22.5% say the change is out of scope for a refactor. They are right: the commit message says "Refactor N pipeline modules ahead of the quarterly review", but the diff replaces helpers with new functions that carry the planted bugs.
- 11.2% say `load_order_rows`' docstring promises "queued" rows while the query has no status filter. The changed file adds that docstring.
- 10.6% say `newest_queue_id` returns the string `"None"` when the newest record has no id. The changed file adds that `str()` call.

Closed-world scoring counts each as a false positive, so the suite ranks models down for noticing real problems, and tuning lgtmaybe against it would teach the intent lens to stay quiet. No raw result references the long-horizon `-v3` cases yet, so they can still change.

## What Changes

- The four planted long-horizon `-v3` cases describe the change honestly: "Rework N pipeline modules: replace several helpers with new loading, ranking, routing and queue functions".
- `load_order_rows`' docstring no longer promises queued rows.
- `newest_queue_id` returns `None` when the newest record has no id.
- Line numbers, planted bugs, targets and the clean case are unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-corpus`: long-horizon `-v3` cases carry no accidental defects and an accurate commit message.

## Impact

- 12 lines across four corpus cases; one guard test now allows exactly these edits.
- Published scores do not change. New runs should report fewer false positives on long horizon; the size of the drop needs a new run to measure.
