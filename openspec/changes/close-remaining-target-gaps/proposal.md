## Why

After the broadened targets in #147, rescoring the stopped lgtmaybe 4.0.0 breadth runs and the published long-horizon runs still left 140 breadth and 593 long-horizon false positives within three lines of a planted target. Most were correct findings:

- Weakened test: 21 correct findings rated `low` fail the `medium` floor, and phrasings such as "Restore a content assertion" miss every keyword.
- One-use factory: findings on the line that calls the factory, such as "Initialize the result slice directly", miss the target and fall near the per-item lookup instead.
- `github-actions-security-v2` was never broadened: "Remove RELEASE_TOKEN from the test step" findings rated `high` fail the `critical` floor, and findings on the `pull_request_target` trigger line are out of range.
- Long-horizon nested loops: "Compute the viable route count once for all carriers" and "Make the per-carrier count depend on the carrier" miss every keyword.

No raw result references the `-v3` cases yet, so they can still change.

## What Changes

- The seven `*-runtime-safety-v3` weakened-test targets add assertion phrasings and accept `low` severity.
- The seven `*-efficiency-design-v3` factory targets add the factory's use site as an alternate line and phrasings such as "directly" and "literal".
- New `github-actions-security-v3` adds token phrasings, the trigger line as an alternate line, and a `high` floor; `breadth-validated-v2` lists it.
- The four long-horizon `-v3` nested-loop targets add carrier and count-once phrasings.
- Every keyword, placed at its own target's lines, still matches only that target.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-corpus`: broadened targets may also add alternate lines and lower a severity floor.

## Impact

- 19 edited and one new corpus case; one edited suite manifest.
- Diagnostic rescoring of the same findings: breadth recall 82.1% → 84.2% and precision 80.1% → 82.2%; long-horizon recall 91.7% → 92.7% and precision 66.6% → 67.4%. Near-target false positives fall from 140 to 64 and from 593 to 426; most of the rest are different issues, such as out-of-scope changes.
- Published scores do not change: published raw results keep their stored ground truth.
