## Why
lgtmaybe now flags tests a change weakens, skips, deletes or rewrites (lgtmaybe issue #1035). No breadth case plants one, so nothing measures the recall that adds or the false positives it could cost on legitimate test edits. Published cases are immutable, so this is a new suite rather than an edit to v3.1.

## What Changes
- Add `breadth-validated-v3.2`: every v3.1 case plus one weakened-test target and one legitimate-edit control per core language (93 cases).
- Targets cover all four patterns: a loosened assertion (Python, Dart), a new skip (TypeScript `it.skip`, Go `t.Skip`), a deleted test whose code stays (Java, Rust) and an expected value rewritten under a commit that claims no behaviour change (JavaScript, scored on the `intent` lens).
- Controls are the edits that look alike: a tightened assertion, a re-enabled skip, a renamed or moved test, regrouped expectations, a test deleted with its code, and the same rewritten expectation under a commit that states the new behaviour.
- v3.2 requires lgtmaybe 4.9.0, the first release with the patterns, and inherits v3.1's spec-assertion documentation correction for the cases it carries.

## Capabilities
### Modified Capabilities
- `benchmark-corpus`: the v3.2 matrix.
- `benchmark-scoring-reporting`: v3.2 is a current, closed-world breadth suite with its own report section, and carries v3.1's documentation correction.
- `benchmark-execution`: the v3.2 release floor.

## Impact
New corpus cases and suite file, matrix and report wiring. No published case, raw result or generated report changes.
