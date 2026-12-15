## Context

`validate_breadth_matrix` takes its shape from `BREADTH_SHAPES`. In v2 each core language has seven cases: runtime-safety (security, correctness, tests, spec), efficiency-design (performance, complexity, ponytail), contract-evolution (documentation, deprecation, intent), architecture, feature-completeness and two clean cases (Dart: feature-completeness is clean). Four of those families carry a saturated lens, so each needs a new version; the unsaturated targets that share a case with them (spec, complexity, ponytail, deprecation) are re-planted at v3 difficulty in the new version.

## Goals / Non-Goals

**Goals:**

- Saturated-lens targets that need cross-function, cross-file or semantic reasoning.
- Decoys that look wrong but are correct, catalogued as forbidden findings.
- The v2 matrix shape, so the existing validation applies unchanged.

**Non-Goals:**

- Harder unsaturated lenses. Spec, complexity, ponytail and deprecation keep v3-level targets.
- Reporting or default-suite changes.

## Decisions

**One scenario per family, ported to every core language.** As in v2, the same defect in seven languages keeps per-language scores comparable.

| family | lens | planted defect | why it is harder than v2 |
|---|---|---|---|
| runtime-safety-v4 | security | new `export_document` loads through `_load` and skips the `_authorize` owner check that `get_document` applies | the sibling path must be compared with `get_document`; the user parameter is still used (logging) |
| | correctness | summary cache key is `(id, revision)` but the cached value depends on `max_sentences` | wrong only on a second call with a different argument |
| | tests | the export denial test asks for `doc-2`, which was never stored; the error type deliberately covers missing and forbidden documents, so it passes with the bypass | needs the fixture and the error design read together |
| | spec | export joins title and body with one newline; the spec requires a blank line | v3 level |
| efficiency-design-v4 | performance | `quote` calls `discount_for` once per line; the change edits `discount_for` (a validity window) in another file, and it scans every discount, so pricing is O(lines × discounts) | the scan is in a helper in another file; both ends are in the diff, so a reviewer without retrieval can assert it |
| | complexity | `shipping_cents` and `shipping_band` repeat the weight ladder and disagree at exactly 500 g (`<=` against `<`) | duplicated branching that hides a real divergence, not lgtmaybe's own nested-if prompt example |
| | ponytail | a string-keyed `ROUNDING_STRATEGIES` registry with one entry | over-abstraction with a concrete cost: a mistyped name fails only at runtime |
| contract-evolution-v4 | intent | a "no behaviour change" refactor to `RetryPolicy(max_retries=3)` makes four attempts where the base made three | needs retries-versus-attempts arithmetic against the base |
| | documentation | `fetch_profile` docs promise `ProfileNotFound`, but `_get` returns `None` on 404 and `_profile_from(None)` returns an empty profile | contradicted two calls away |
| | deprecation | the language's v3 deprecated API | v3 level |
| architecture-v2 | architecture | a new storage adapter lets its own unique-key error escape `add`, breaking the port's `DuplicateOrder` contract, and the domain `place_order` catches that storage-specific error to translate it | behaviour is correct end to end, so no correctness lens credits it; only the layering is wrong |

**Spans and severity.** Every target lists `spans` covering the changed function and, for two-place defects, its pair: `get_document`/`_authorize` for the export bypass, `delays()` for intent, the stored fixture for the tests target, `discount_for` for performance. Security, intent and performance floors are `low`, because lgtmaybe tells models to hedge on code they cannot see. Keywords name the symbol or concept (`max_sentences`, `discount_for`, `IntegrityError`) and cover British spellings and phrasings that missed in a simulated review.

**Clean cases.** Each `-clean-context-v3` case is a 20 to 60 added-line change with an honest commit message, so the intent lens runs. The core cases add a literal-substring user search that escapes LIKE wildcards and binds every value; the GitHub Actions case runs CI on `pull_request` with a read-only token and SHA-pinned actions.

**Port alignment.** Every port bounds the page size, validates discount percentages at construction, and rejects unknown SKUs explicitly. Dart's deprecation target is an SDK member (`HttpStatus.NOT_FOUND`); Rust uses `str::trim_left` because `std::env::home_dir` is no longer deprecated.

**Decoys.** Allowlisted `ORDER BY` interpolation with parameterised values, fetching `page_size + 1` rows to detect a next page, half-up cent rounding by `+ 50` then floor division, a `None` default replaced inside the constructor, the adapter importing the domain model, bound parameters and transaction handling in the new storage adapter. Each is a forbidden entry more than three lines from any target or with disjoint keywords.

**Keyword independence is tested strictly.** For every new case, each keyword at each catalogued line, alternate line and span line must match only its own target, and no decoy's keywords may match a target.

## Risks / Trade-offs

- [A model reports a real but uncatalogued issue] → Closed-world scoring counts it as a false positive. Each case was run or reviewed to keep it to its planted defects.
- [Cross-cutting security cases stay saturated] → They are outside the core matrix and carried unchanged; hardening them is a separate change.

## Migration Plan

Additive. To roll back, delete the 36 cases, the manifest and the shape entry.
