## Context

See proposal.md. The lgtmaybe side is specified in lgtmaybe's `openspec/changes/add-completeness-lens/` (PR MattJColes/lgtmaybe#937). Its parts that shape these cases:

- It finds a **member** the diff adds to a container (enum body, const block, class-level constants, literal mapping keys) that already holds at least three members, using its ast-grep language table: Python, TypeScript/TSX, JavaScript, Go, Java, Rust, Ruby. **No Dart.**
- A **sibling site** is an unchanged, non-test, non-changelog file that names at least `max(3, ceil(0.75 x siblings))` siblings in any spelling (as written, snake, kebab, SCREAMING, camel, Pascal, string value) and never names the member.
- Findings point at the site file and a line in its excerpt. They post in the review body, capped at `medium`.
- The lens is on by default and runs only when a site qualifies.

This repo builds a two-commit repository from `base/` then `changed/` and runs `lgtmaybe review --base bench-base`. lgtmaybe's local corpus is that worktree, so sibling sites in `base/` are visible to it. Matching is file, line within three, one keyword, and minimum severity (`scoring._matches`). Matrix validation is hard-coded to 32 cases, ten lenses and the two existing breadth IDs (`corpus.validate_breadth_matrix`, `runner.py`).

## Goals / Non-Goals

**Goals:**

- Measure, per model, whether the feature-completeness lens confirms a real sibling-site gap (recall) and leaves a qualifying but correct site alone (precision).
- Keep `breadth-validated` results and rankings byte-identical.

**Non-Goals:**

- Measuring lgtmaybe's deterministic discovery. Every case is built so discovery finds its sites. A case where discovery misses is a case bug, fixed in a versioned replacement.
- Gaps in changed files, test-file sites, or gaps with no sibling pattern. The lens does not look for those.
- GitHub Actions and Terraform feature-completeness cases.

## Decisions

### D1. A new breadth suite, not a separate diagnostic

`breadth-feature-completeness` = the 32 `breadth-validated` cases + 7 new ones. It measures the same property (coverage across languages and lenses), so it ranks like breadth, but in its own section, because adding cells changes balanced recall. `breadth-validated` keeps its section and ID. The name says what it measures beyond `breadth-validated`. If you prefer a different name, only the manifest ID and constants change.

Alternative considered: a diagnostic suite compared with `bench compare`. Rejected at the user's request, so models are ranked on feature completeness alongside everything else.

### D2. Matrix rules per suite

Replace the hard-coded checks with a small per-suite table: lens set, case count, cases and clean cases per language, and which languages need a feature-completeness cell. `breadth` and `breadth-validated` keep their current values. `breadth-feature-completeness`: eleven lenses, 39 cases, five cases per core language (four defect and one clean, except Dart with three defect and two clean), feature-completeness cells for six languages, 76 primary cells. `LENSES` gains `feature-completeness`. The ten-lens set becomes `MATRIX_LENSES`, so a completeness entry fails validation in the existing suites.

### D3. Feature-completeness targets name unchanged files

Validation for a `feature-completeness` entry checks that the file exists in both trees and is byte-identical. It also checks that the changed revision adds a member, by a small per-language regex over the case's declared member file (`case.json` gains `feature_completeness.member_file` and `feature_completeness.member`). Finally, it counts the sibling spellings in the target file using the same expansion lgtmaybe documents. This is a fixture check, not a reimplementation of lgtmaybe, and the case's own tests pin it. The site file must sit in `changed/` too, because validation reads `changed/<file>`.

### D4. Case catalogue

Each gap case implements its feature realistically: the member, its new behaviour, and at least one site updated in the diff. It leaves exactly one site without the member. Sites are short (about seven lines) and the catalogue line is the last sibling entry, so any anchor the model picks within the construct falls inside the three-line window. Runtime breaks need `medium`; user-facing listings need `low`. Each case's `commit_message` states the feature, so the intent lens has nothing to contradict.

| Case | Member added | Updated in the diff | Gap (target) | Trap (forbidden) |
|---|---|---|---|---|
| `python-feature-completeness-gap-v1` | `Provider.ZAI` in a 5-member `StrEnum` | `auth.py` key lookup | `factory.py` builder map: `KeyError` on first `zai` review (`medium`) | `region.py` `match` whose `case _: return False` is right: Z.ai has no region |
| `typescript-feature-completeness-gap-v1` | `Channel.Slack` in a 4-member string enum | `senders.ts` registry | `quota.ts` `switch` whose `default` throws: every Slack send fails (`medium`) | `format.ts` `supportsHtml` `switch` whose `default: return false` is right: Slack takes mrkdwn |
| `javascript-feature-completeness-gap-v1` | `Status.ARCHIVED` in a 4-key frozen object | `transitions.js` | `docs/statuses.md` table missing `archived` (`low`) | `badge.js` colour map with `?? 'grey'`, right for archived |
| `go-feature-completeness-gap-v1` | `KindAdjustment` in a 4-const `iota` block | `validate.go` | `ledger.go` `map[Kind]func` registry: nil func call panics (`medium`) | `visibility.go` `CustomerVisible` `switch` whose `default: return false` is right: the diff documents adjustments as internal |
| `java-feature-completeness-gap-v1` | `PaymentMethod.CRYPTO` in a 4-constant enum | `Checkout.java` | `FeeSchedule.rate` `switch` whose `default` throws `IllegalArgumentException` (`medium`) | `Refunds.refundable` `switch` whose `default: return false` is right: the diff documents crypto as final |
| `rust-feature-completeness-gap-v1` | `Region::ApNorth` in a 4-variant enum | `endpoints.rs` | `config.rs` `FromStr` with `_ => Err(..)`: `ap-north` in config fails to parse (`medium`) | `capacity.rs` `GPU_REGIONS` (3 of 4 siblings), a deliberate subset: the diff says ApNorth launches without GPUs |
| `dart-feature-completeness-clean-v1` (clean) | `Tier.startup` in a 4-value enum | `pricing.dart` exhaustive `switch`, `docs/tiers.md` | none | `clean_trap`: every listing is updated in the diff, and `limits.dart` iterates `Tier.values` generically |

Rust and Java avoid exhaustive constructs (a `match` with no wildcard, a switch expression) as targets, because the changed revision would not build. Each language's site is a construct that compiles and fails at run time, which is the gap the lens exists for.

Keywords per target: the member's spelling, plus one or two domain words (`builder`, `quota`, `statuses`, `ledger`, `fee`, `parse`). Severity minimums follow the table.

### D5. Runner and profile switch

`ResolvedProfile.feature_completeness: bool = True`. `_command` adds `--feature-completeness` / `--no-feature-completeness` only when `_review_option_supported(executable, "--feature-completeness")`. Raw configuration records `feature_completeness` as `true`, `false` or `"unsupported"`. `--no-feature-completeness` on the CLI is an override, so it resolves to `diagnostic-custom-v1`. Before any model call, `execute_benchmark` checks that a suite with a feature-completeness target is running on a release that supports the option, and fails with the release version and the missing option.

### D6. Reporting

Add `BREADTH_FEATURE_COMPLETENESS_SUITE_ID` and a README section ahead of "Validated breadth", empty-state text until a complete canonical run exists. The per-lens tables show the lens as `feature-completeness`. The existing `completeness` column, which means lens calls that returned parseable findings, keeps its name and meaning; lgtmaybe named the lens `feature-completeness` so the two never read alike. The CLI default suite moves to `breadth-feature-completeness` only after the first complete canonical run lands, as task 6.2. Until then `breadth-validated` stays the default.

## Risks / Trade-offs

- [lgtmaybe ships different thresholds or spellings than its proposal] → D3 validation reads the thresholds from named constants here. Task 6.1 runs one repeat per new case on the release and confirms from the audit trace that the feature-completeness lens ran and was shown the target site, before any canonical run.
- [Other lenses flag the realistic feature code] → keep the feature code minimal and correct, and review every changed line before freezing, as `breadth-validated` did. Closed-world scoring makes any slip a false positive for every model.
- [A model is right but phrased off-keyword] → keywords include the member spelling, which any useful finding must name.
- [The Dart cell is never measured] → documented in the matrix table. When lgtmaybe can parse Dart, a new suite ID adds the cell.
