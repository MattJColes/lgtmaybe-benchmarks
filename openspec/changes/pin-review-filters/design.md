## Context

See proposal.md for why. The feature-completeness switch is the precedent. A profile field, a CLI override that makes the run diagnostic, and a probe of the release's help output decide what is passed, with `unsupported` recorded when the release predates the option. Before #955, lgtmaybe's `min_confidence` defaulted to 0 and it had no broad-finding drop, so every published run was unfiltered.

## Goals / Non-Goals

**Goals:**

- Canonical runs measure every lens's output unfiltered on every lgtmaybe release, so lens scores stay comparable across releases and with published runs.
- The filters' effect is measurable per lens with a diagnostic run.

**Non-Goals:**

- Ranking filtered runs. Diagnostic runs stay out of canonical leaderboards, as today.
- Changing any published result or report.

## Decisions

**Pin canonical profiles unfiltered, not to lgtmaybe's new defaults.** The benchmark measures lenses. A filter that runs after them hides what each lens found, and pinning to whatever the release defaults to would let a release change scores without a lens changing. The cost is that canonical scores do not show lgtmaybe's out-of-the-box precision. The diagnostic pair shows that instead.

**Overrides, not a new named profile.** `--profile canonical-breadth --min-confidence 5 --drop-broad-findings` already yields a recorded `diagnostic-custom-v1` run with the overrides listed, and `bench compare` already pairs two runs. A named profile would duplicate that.

**Probe each option separately.** `--min-confidence` and `--drop-broad-findings` arrived in different releases. When a release lacks an option, its behaviour already equals the pinned value, so the runner omits the flag and records `unsupported`. Asking for a non-default value there fails before any model call, because the run would otherwise claim a setting it never used.

## Risks / Trade-offs

- [Canonical precision understates what users get with default filters] → The diagnostic pair measures it; the README says how to run it.
