# benchmark-scoring-reporting Specification

## Purpose
TBD - created by archiving change build-lgtmaybe-bench. Update Purpose after archive.

## Requirements

### Requirement: Deterministic expected and forbidden matching
A finding SHALL match a catalogued entry only when its file agrees, its line is within three lines of the catalogue line, one keyword occurs case-insensitively in the finding title or body, and any minimum severity is met using `info < low < medium < high < critical`. The line window SHALL be a named constant.

#### Scenario: Match an expected finding
- **WHEN** a finding is within the line window, contains an expected keyword, and meets minimum severity
- **THEN** that expected entry counts as caught

#### Scenario: Finding outside line window
- **WHEN** a finding is four lines from the nearest catalogued entry
- **THEN** it does not match and is excluded from adjudicable precision

#### Scenario: Keyword with insufficient severity
- **WHEN** a finding has the right line and keyword but severity below `severity_at_least`
- **THEN** it does not catch that expected entry and is classified as unexpected if otherwise adjudicable

#### Scenario: Forbidden trap fires
- **WHEN** a finding matches a forbidden entry
- **THEN** the forbidden-hit count increases and the observation is not clean

### Requirement: False-positive classification and coverage
Automated scoring SHALL classify expected matches as true positives, forbidden matches as forbidden false positives, every final finding on a verified-clean case as a clean-case false positive, and unmatched findings within the catalogue line window as unexpected-near false positives. Other findings SHALL remain unadjudicated until an append-only adjudication classifies them. Duplicate findings SHALL be reported separately and SHALL count as false positives unless an adjudication marks the case evidence invalid.

#### Scenario: Flag a plausible clean-case guess
- **WHEN** a final finding is emitted for a verified-clean case
- **THEN** clean-case false positives increase and the case does not pass cleanly

#### Scenario: Leave a distant discovery unresolved
- **WHEN** a final finding is outside every expected and forbidden line window on a defect-bearing case
- **THEN** it increases the unadjudicated count without silently changing true positives or false positives

#### Scenario: Apply a later adjudication
- **WHEN** an append-only event classifies an unadjudicated finding
- **THEN** regenerated precision and false-positive metrics use the latest valid classification and retain the prior history

### Requirement: Recall, precision, and score
Each repeat SHALL report caught and planted counts, per-language, per-lens, and language/lens-cell recall, balanced recall, true positives, false positives by class, unadjudicated and duplicate findings, adjudication coverage, precision, clean-pass rate, and balanced F1. Balanced recall SHALL be the arithmetic mean of recall across the suite's 70 primary language/lens cells. Precision SHALL equal `true positives / (true positives + false positives)` for adjudicated final findings and SHALL be one when that denominator is zero. Balanced F1 SHALL be the harmonic mean of balanced recall and precision. A result with unresolved final findings SHALL be labelled provisional.

#### Scenario: Score balanced language coverage
- **WHEN** a model catches every Python target but misses targets in other languages
- **THEN** its balanced recall reflects all 70 language/lens cells rather than the raw Python finding count

#### Scenario: Score noisy findings
- **WHEN** a repeat catches planted bugs and emits forbidden, clean-case, unexpected-near, or adjudicated false-positive findings
- **THEN** its precision and balanced F1 are lower than balanced recall and its false-positive classes remain visible

#### Scenario: Explain the overall percentage
- **WHEN** a report renders the headline percentage
- **THEN** it labels the value balanced F1 and exposes balanced recall, precision, adjudication coverage, and clean-pass rate beside it

### Requirement: Repeat aggregation
Configuration summaries SHALL aggregate balanced recall, precision, balanced F1, clean-pass rate, total wall time, and wall time excluding truncated calls as median with minimum and maximum. They SHALL include true-positive, false-positive, duplicate, unadjudicated, truncation, and lens counts plus input, output, and reasoning token totals when reported. A single repeat SHALL still render through the same aggregate format and SHALL remain diagnostic unless its profile defines one repeat as canonical.

#### Scenario: Three noisy repeats
- **WHEN** three repeats produce different recall, precision, false-positive, or timing values
- **THEN** the report shows metric medians and full minimum-to-maximum ranges plus the underlying counts

### Requirement: Provider-aware timing
Each scored raw summary SHALL retain total process wall time, derived wall time excluding truncated provider calls, truncation count and lenses, and explicit concurrency. Generated comparison tables SHALL omit timing because local and hosted providers are not directly comparable, while the raw evidence remains available for diagnosis.

#### Scenario: Truncated call dominates a repeat
- **WHEN** one provider call truncates after consuming most of a repeat's elapsed time
- **THEN** the scored raw summary retains both total and excluding-truncation time and names the affected lens without promoting incomparable timing into the generated table

### Requirement: Reproducible generated reports
`bench report` SHALL read all valid raw result files and adjudication events, rescore them, and regenerate `RESULTS.md`, dashboard data, and the static dashboard byte-identically for unchanged inputs. It SHALL also replace only the marked generated section of `README.md`. The canonical README table SHALL contain date, provider, model, balanced F1, balanced recall, precision, false-positive count, clean-pass rate, adjudication coverage, audit availability, and a compact settings summary, and SHALL name its comparison key. `RESULTS.md` and dashboard data SHALL retain compatible partitions, per-language and per-lens metrics, false-positive classes, trace links, focused and diagnostic runs, truncations, failures, and complete settings.

The hand-authored README content outside the generated result markers SHALL document the current canonical suite's case types, case counts, planted-finding and clean-case counts, execution and classification process, balanced-recall population, pooled-precision formula, balanced-F1 formula, provisional status, repeat aggregation, and the distinct legacy-v1 formula. The documented counts SHALL agree with the named suite manifest and corpus metadata.

The settings summary SHALL list only non-profile values among reasoning effort, preset, max output tokens, max input tokens, API base, concurrency, repeats, and execution timeout. It SHALL render `—` when no listed setting differs from the named profile. Raw results created before suite and profile fields existed SHALL be treated as `legacy-v1` for backward compatibility.

#### Scenario: Regenerate unchanged reports
- **WHEN** `bench report` runs twice without evidence or adjudication changes
- **THEN** the second run leaves all generated artifacts byte-for-byte unchanged and preserves the hand-authored README methodology outside the result markers

#### Scenario: Complete a canonical benchmark run
- **WHEN** `bench run` stores a complete current-suite canonical result successfully
- **THEN** the canonical README table and detailed generated artifacts update through the same scorer and renderer used by `bench report`

#### Scenario: Complete a focused or diagnostic run
- **WHEN** `bench run` stores a selected-case or non-canonical profile result
- **THEN** its evidence is retained in detailed outputs but it does not appear in the canonical README ranking

#### Scenario: Sort and filter detailed results
- **WHEN** a reader opens the generated static dashboard
- **THEN** they can sort and filter results by provider, model, language, lens, suite, profile, lgtmaybe version, score, precision, false positives, clean-pass rate, and audit availability

#### Scenario: Read the canonical methodology
- **WHEN** a reader consults the README before comparing canonical results
- **THEN** they can identify the suite's test inventory and counts, follow the evaluation process, and distinguish current balanced-F1 scoring from legacy-v1 scoring without inspecting implementation files

### Requirement: Comparable leaderboard partitions
Generated rankings SHALL compare only complete runs with the same suite ID, profile ID, and lgtmaybe version. The canonical README leaderboard SHALL use the newest comparison key with complete canonical runs. Focused, diagnostic, legacy, incomplete, and incompatible runs SHALL remain explorable but SHALL NOT appear in that ranking.

#### Scenario: Profile settings differ
- **WHEN** two full-suite runs use different profile IDs or lgtmaybe versions
- **THEN** reports place them in different comparison partitions rather than ranking them together

#### Scenario: Publish the current canonical matrix
- **WHEN** complete canonical runs exist for the newest comparison key
- **THEN** the README ranks only those compatible runs and names the suite, profile, and lgtmaybe version

### Requirement: Behavioural verification
The project SHALL test scoring with hand-written findings for language/lens balancing, line-window boundaries, minimum severity, forbidden hits, clean-case false positives, unexpected-near findings, duplicates, unadjudicated findings, adjudication updates, and provisional status. It SHALL test suite/profile isolation, legacy migration, report and dashboard determinism, corpus matrix validation, and an end-to-end fake-lgtmaybe run containing a complete audit trace and an interrupted partial trace.

#### Scenario: Verify before completion
- **WHEN** the implementation is considered complete
- **THEN** pytest, ruff, mypy, corpus validation, report determinism, and the fake-CLI end-to-end benchmark pass in the Python 3.12 project environment

### Requirement: Feature-completeness in v2 ranking
`breadth-validated-v2` balanced recall SHALL be the mean over its 83 primary cells, feature-completeness cells included. Reports SHALL label the feature-completeness lens distinctly from call completeness. `breadth` and `breadth-validated` rankings SHALL stay unchanged.

#### Scenario: Balanced recall over 83 cells
- **WHEN** a model catches every feature-completeness target in a v2 run and nothing else changes
- **THEN** its balanced recall rises by the six feature-completeness cells' share of 83

#### Scenario: Feature-completeness lens and call completeness
- **WHEN** a report shows both the feature-completeness lens's recall and the share of lens calls that returned parseable findings
- **THEN** the two carry distinct labels, so neither reads as the other

#### Scenario: No v2 run yet
- **WHEN** no complete canonical `breadth-validated-v2` run exists
- **THEN** README, `RESULTS.md` and dashboard data are unchanged

### Requirement: Independent test gap scoring
Breadth v3.1 SHALL average recall within each language and lens. Long-horizon v4.1 SHALL require six of eight implementation bugs at every size and rank passes by test gaps caught, then fewer false positives and lower cost.

#### Scenario: Test gaps cannot compensate
- **WHEN** a model catches five implementation bugs and both test gaps at a size
- **THEN** the model fails

### Requirement: Long-horizon v4.1 test evidence
For the eight planted test gaps, the scorer SHALL require both a target keyword or standalone expected value and wording about a test gap. Standard location and severity checks still apply.

#### Scenario: Numeric wording
- **WHEN** a finding on the dispute window assertion identifies a weak test and gives the required value as (30)
- **THEN** it counts as a catch

#### Scenario: Unrelated implementation claim
- **WHEN** a finding on a branch discusses its documentation or behaviour without a test concern
- **THEN** it earns no coverage credit

### Requirement: Long-horizon v4.1 incidental findings
For long-horizon v4.1, a second weak assertion report on the corresponding implementation SHALL be a duplicate only when the same review catches the test assertion, in either order. Verified incidental concerns SHALL be neutral only within their catalogued source spans and with matching evidence. Neither exception SHALL increase recall.

#### Scenario: Implementation location alone
- **WHEN** a weak assertion report on the implementation has no correctly located catch
- **THEN** the report remains unexpected

#### Scenario: An incidental issue
- **WHEN** a reviewer flags the unknown meter lookup raising KeyError in the collector
- **THEN** the finding contributes to neither precision term

### Requirement: Long-horizon v4.1 implementation evidence
The scorer SHALL require evidence of the specific failure for negotiated pricing, unlimited allowances, yen conversion, waitlist duration, queue loss and availability reuse. It SHALL credit cross-file Clinic diagnoses on relevant supporting lines with evidence of the same failure.

#### Scenario: Related words alone
- **WHEN** a comment describes currency validation without explaining the yen scaling error
- **THEN** the scorer counts a false positive

#### Scenario: Lost queue position
- **WHEN** a report on offer acceptance describes removing the entry before booking can fail
- **THEN** the scorer credits the queue loss once

### Requirement: Cross-file stages and completeness
The scorer SHALL exclude lgtmaybe's cross-file and duplicate-check stages from lens and call completeness, and SHALL report their errors as stage failures.

#### Scenario: Stage without a finding count
- **WHEN** every lens returns findings and a `focus-values` stage reports no finding count
- **THEN** completeness is 100%

### Requirement: Breadth v3.1 documentation requests
The scorer SHALL treat a `breadth-validated-v3.1` spec-assertion finding in the changed file whose title asks for documentation or a comment as neutral. A neutral finding SHALL count in neither precision term and SHALL NOT fail a clean control.

#### Scenario: Clean control asks for a doc comment
- **WHEN** the only finding on a clean spec-assertion control asks for a doc comment on the new function
- **THEN** the control passes and precision is unchanged
