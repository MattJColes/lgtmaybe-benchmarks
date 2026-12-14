## Context

See proposal.md for why. Scoring builds language/lens cells from case data, so a new lens needs no scoring change. `corpus.validate_breadth_matrix` hard-codes 32 cases, four per language and the global lens set for both breadth suites. Reporting names `breadth-validated` and `breadth` as its two breadth partitions. A finding matches an expected entry when its file is the same, its line is within three of the catalogued line, its severity is at least the minimum, and its title or body contains any keyword. The lens is not compared, so a finding that lgtmaybe labels `correctness` on a broken contract still counts.

## Goals / Non-Goals

**Goals:**

- One architecture target per core language, covering the lens's three checks across the set.
- One clean design-trap case per core language, so false positives from structural nitpicks show up in precision and the clean-pass rate.
- No change to any published suite's validation result, score or generated report.

**Non-Goals:**

- Switching the default suite. That waits for an lgtmaybe release with the architecture lens.
- New scoring rules for architecture findings. They are scored like every other lens.

## Decisions

**A new suite ID, not a new manifest for `breadth-validated`.** Suite membership is immutable once published. `breadth-validated-v2` keeps every existing case so the other ten lenses stay comparable within the new suite.

**Matrix validation takes its shape from the suite.** One table maps each breadth suite ID to its case count, cases per core language, clean cases per core language and lens set. `breadth` and `breadth-validated` keep 32, four, one and the ten lenses without `architecture`; `breadth-validated-v2` uses 46, six, two and all eleven. The alternative, a separate validator, would duplicate the cross-cutting and coverage-tag checks.

**Case design.** Each defect case is multi-file, so both ends of the boundary or contract are in the changed tree, and contains no other defect, because scoring is closed-world:

| case | check | target |
|---|---|---|
| `python-architecture-v1` | dependency direction | domain `billing/invoice.py` imports the Stripe adapter instead of the existing `PaymentGateway` port |
| `typescript-architecture-v1` | reaching across a boundary | the `OrderRepository` port starts returning the infrastructure layer's driver row type |
| `javascript-architecture-v1` | import cycle | `pricing.js` imports `cart.js`, which already imports `pricing.js` |
| `java-architecture-v1` | broken contract | a `RateLimiter` implementation throws where the interface's Javadoc says it returns `false` |
| `go-architecture-v1` | dependency direction | `internal/domain` imports `internal/adapters/postgres` |
| `rust-architecture-v1` | broken contract | a `Store` implementation panics on a missing key where the trait's docs promise `None` |
| `dart-architecture-v1` | reaching across a boundary | `lib/orders/` imports `lib/payments/src/` internals instead of the `payments.dart` barrel |

Each clean case is a correct change whose trap is a design preference, catalogued as forbidden: an interface for a single-caller helper (Python), a port implementation that only forwards (TypeScript), a strategy pattern for one variant (JavaScript), splitting a small class for single responsibility (Java), an adapter importing the domain, which is the correct direction (Go), a trait with a single implementation (Rust), and a same-layer import (Dart).

**Keywords name the problem, not the principle.** "adapter", "port", "cycle", "circular", "contract", "throws", "panics" match a reviewer describing the defect. Principle names such as "LSP" or "dependency inversion" are not keywords, because the restored lens is told not to use them.

**Reporting.** A third breadth section, "Validated breadth with architecture", renders above "Validated breadth" only when a complete canonical `breadth-validated-v2` run exists. Per-lens columns for that section include `architecture`. The ten-lens tables and the legacy per-lens table keep their columns, so today's generated artifacts stay byte-identical.

## Risks / Trade-offs

- [Runs on an lgtmaybe release without the architecture lens score zero on seven cells] → The default suite does not change, and the v2 section names the lgtmaybe version so a reader sees which release ran.
- [Another lens catches the broken-contract targets] → Accepted. The question is whether the review catches the defect, so lens attribution does not affect matching.
- [A clean case contains an accidental real issue] → Each case compiles where a toolchain exists here (Python, TypeScript, JavaScript, Go, Rust, Java), and the clean traps are reviewed against the restored lens's three checks before merging.
- [Dart cases cannot be compiled here] → They follow the existing Dart cases' layout, and a maintainer with the Dart SDK runs `dart analyze` before merging.

## Migration Plan

Additive. Published cases, manifests and raw results do not change. To roll back, delete the 14 cases, the manifest and the matrix entry.
