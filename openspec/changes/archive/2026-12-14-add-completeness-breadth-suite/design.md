## Context

See proposal.md. The lgtmaybe side is specified in lgtmaybe's `openspec/changes/add-completeness-lens/` (PR MattJColes/lgtmaybe#937). These parts of it shape the cases:

- It finds a **member** the diff adds to a container (enum body, const block, class-level constants, literal mapping keys) that already holds at least three members. It uses its ast-grep language table: Python, TypeScript/TSX, JavaScript, Go, Java, Rust and Ruby. **No Dart.**
- A **sibling site** is an unchanged, non-test, non-changelog file that names at least `max(3, ceil(0.75 x siblings))` siblings in any spelling and never names the member. The spellings are as written, snake, kebab, SCREAMING, camel, Pascal and string value.
- Findings point at the site file and a line in its excerpt. They post in the review body, capped at `medium`.
- The lens is on by default and runs only when a site qualifies.

This repo builds a two-commit repository from `base/` then `changed/` and runs `lgtmaybe review --base bench-base`. lgtmaybe's local corpus is that worktree, so sibling sites in `base/` are visible to it. A finding matches on file, a line within three, one keyword and the minimum severity (`scoring._matches`). `corpus.BREADTH_SHAPES` gives each breadth suite a uniform shape: case count, cases and clean cases per language, and a lens set. `runner.py` validates the matrix only for `breadth` and `breadth-validated`.

## Goals / Non-Goals

**Goals:**

- Measure, per model, whether the feature-completeness lens confirms a real sibling-site gap (recall) and leaves a qualifying but correct site alone (precision).
- Keep `breadth` and `breadth-validated` results and rankings byte-identical.

**Non-Goals:**

- Measuring lgtmaybe's deterministic discovery. Every case is built so discovery finds its sites. A case where discovery misses is a case bug, fixed in a versioned replacement.
- Gaps in changed files, test-file sites, or gaps with no sibling pattern. The lens does not look for those.
- GitHub Actions and Terraform feature-completeness cases.

## Decisions

### D1. Add into `breadth-validated-v2`

v2 has no stored results, so its manifest is not published and can still grow. The seven cases are appended after its 46. One current breadth suite measures both new lenses, and it ranks in v2's existing section. A separate suite would split the leaderboard for no gain.

Alternative considered: a separate `breadth-feature-completeness` suite on top of `breadth-validated`. Rejected because v2 is not live yet, so there is nothing to keep stable.

### D2. Shape exemptions in `BreadthShape`

`BreadthShape` gains `clean_overrides` (per-language clean count) and `exempt_cells` (language/lens cells the suite does not require). v2 becomes `BreadthShape(53, 7, 2, LENSES, clean_overrides={"dart": 3}, exempt_cells={("dart", "feature-completeness")})`, which gives 83 cells and 17 clean core-language cases. An exempt cell with an entry fails validation, so the Dart exemption cannot hide a stray target. `TEN_LENSES` drops `feature-completeness` as well as `architecture`, so a feature-completeness entry fails in `breadth` and `breadth-validated`. The runner validates every suite in `BREADTH_SHAPES`, not only the two older IDs.

### D3. Feature-completeness entries name unchanged files

For every entry with lens `feature-completeness`, expected or forbidden, discovery checks four things:

- The file is byte-identical in `base/` and `changed/`. Validation already reads `changed/<file>`, so the site sits in both trees.
- `case.json` has a `feature_completeness` object with `member_file`, `member` and `siblings` (at least three names).
- The member appears in the changed `member_file` and not in its base copy, and every sibling appears in the base copy.
- The site file names at least `max(3, ceil(0.75 x len(siblings)))` siblings and no spelling of the member.

Spellings come from splitting a name into words and rendering them as written, snake, kebab, SCREAMING, camel and Pascal. Words are split on underscores, hyphens and case changes. A name is matched only when it is not part of a longer identifier. The sibling list is declared rather than parsed, so the check stays a fixture check and never reimplements lgtmaybe's ast-grep discovery. Entries for other lenses keep the current rule: the file exists in `changed/` and the line is in range.

### D4. Case catalogue

Each gap case implements its feature realistically: the member, its new behaviour, and at least one site updated in the diff. It leaves exactly one site without the member. Sites are short (about seven lines), and the target line sits near the middle of the construct, so an anchor anywhere in it falls inside the three-line window. Each new member is appended last, so no existing ordinal or index shifts. Runtime breaks need `medium`; user-facing listings need `low`. Each case's `commit_message` states the feature, so the intent lens has nothing to contradict.

| Case | Member added | Updated in the diff | Gap (target) | Trap (forbidden) |
|---|---|---|---|---|
| `python-feature-completeness-gap-v1` | `Provider.ZAI` in a 5-member `StrEnum` | `auth.py` key lookup | `factory.py` builder map: `KeyError` on the first `zai` review (`medium`) | `region.py` `match` whose `case _: return None` is right, because Z.ai has no region |
| `typescript-feature-completeness-gap-v1` | `Channel.Slack` in a 4-member string enum | `senders.ts` registry | `quota.ts` `switch` whose `default` throws, so every Slack send fails (`medium`) | `format.ts` `supportsHtml` `switch` whose `default: return false` is right, because Slack takes mrkdwn |
| `javascript-feature-completeness-gap-v1` | `Status.ARCHIVED` in a 4-key frozen object | `transitions.js` | `docs/statuses.md` table missing `archived` (`low`) | `badge.js` colour map with `?? 'grey'`, which is right for archived |
| `go-feature-completeness-gap-v1` | `KindAdjustment` in a 4-const `iota` block | `validate.go` | `ledger.go` `map[Kind]func` registry, where the nil func call panics (`medium`) | `visibility.go` `CustomerVisible` `switch` whose `default: return false` is right, because the diff documents adjustments as internal |
| `java-feature-completeness-gap-v1` | `PaymentMethod.CRYPTO` in a 4-constant enum | `Checkout.java` | `FeeSchedule.rate` `switch` whose `default` throws `IllegalArgumentException` (`medium`) | `Refunds.refundable` `switch` whose `default: return false` is right, because the diff documents crypto as final |
| `rust-feature-completeness-gap-v1` | `Region::ApNorth` in a 4-variant enum | `endpoints.rs` | `config.rs` `FromStr` with `_ => Err(..)`, so `ap-north` in config fails to parse (`medium`) | `capacity.rs` `GPU_REGIONS` (3 of 4 siblings), a deliberate subset, because the diff says ApNorth launches without GPUs |
| `dart-feature-completeness-clean-v1` (clean) | `Tier.startup` in a 4-value enum | `pricing.dart` exhaustive `switch`, `docs/tiers.md` | none | `clean_trap`: every listing is updated in the diff, and `limits.dart` iterates `Tier.values` generically |

Rust and Java avoid exhaustive constructs as targets, such as a `match` with no wildcard or a switch expression, because the changed revision would not build. Each site is a construct that compiles and fails at run time, which is the gap the lens exists for.

Keywords per target: the member's spelling, plus one or two domain words (`builder`, `quota`, `statuses`, `ledger`, `fee`, `parse`). Severity minimums follow the table.

### D5. Runner and profile switch

`ResolvedProfile.feature_completeness: bool = True`. `_command` adds `--feature-completeness` or `--no-feature-completeness` only when `_review_option_supported(executable, "--feature-completeness")`. Raw configuration records `feature_completeness` as `true`, `false` or `"unsupported"`. `--no-feature-completeness` on the CLI is an override, so it resolves to `diagnostic-custom-v1`. Before any raw file is reserved, `execute_benchmark` checks whether the selected cases hold a feature-completeness entry. If they do and the release lacks the option, it fails with the release version and the missing option. The settings summary and `bench compare` treat the switch like the other review switches. A value of `"unsupported"` is never labelled as off.

### D6. v2 is the default suite

`bench run` defaults to `--suite breadth-validated-v2`. lgtmaybe 3.2.0 ships neither new lens, so a default run fails fast through D5 until it does. That is deliberate: a default run that scored every new cell as missed would be worse than a loud failure. The failure names `--suite breadth-validated` as the way to run today's suite. Reporting keeps v2 in its own section, omitted until a complete canonical v2 run exists, so the README does not change until then.

### D7. Reporting

v2's balanced recall is the mean over its 83 cells. The per-lens output shows the lens as `feature-completeness`. The existing `completeness` column keeps its name and meaning: lens calls that returned parseable findings. lgtmaybe named the lens `feature-completeness` so the two never read alike.

## Risks / Trade-offs

- [lgtmaybe ships different thresholds or spellings than its proposal] → D3 reads the thresholds from named constants here. Task 6.1 runs one repeat per new case on the release, and confirms from the audit trace that the lens ran and was shown the target site, before any canonical run.
- [Other lenses flag the realistic feature code] → keep the feature code minimal and correct, and review every changed line before freezing, as `breadth-validated` did. Closed-world scoring makes any slip a false positive for every model.
- [A model is right but phrased off-keyword] → keywords include the member spelling, which any useful finding must name.
- [The Dart cell is never measured] → documented as an exempt cell. When lgtmaybe can parse Dart, a new suite ID adds it.
- [The default run fails until lgtmaybe releases the lenses] → the error says why and names the older suite. The default follows the suite the leaderboard is moving to.
