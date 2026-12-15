## Context

Raw observations store `input_tokens` and `output_tokens`. Their `cost_usd` is null for most OpenRouter runs, so it cannot be the source. Each corpus case keeps its `base/` and `changed/` trees, which give its changed lines.

Finished lgtmaybe 4.1.0 runs on 2026-12-15 show why one unit does not fit both suites:

- Long-horizon cases change 543 to 2,265 lines. For most models cost rises roughly in line with size: Claude Sonnet 5.5 cost $0.68 at 543 lines and $3.33 at 2,265.
- Breadth cases change a median of 42 lines. Fixed overhead dominates, so Sonnet costs $2.55 per 1,000 lines there against $1.47 on long-horizon.

## Goals / Non-Goals

**Goals:**

- Show a rough, comparable cost beside each score.
- Keep `bench report` offline and byte-identical for unchanged inputs.

**Non-Goals:**

- Reproducing a provider invoice, or estimating hardware and power for self-hosting.
- A combined score-per-dollar number. Very cheap, weak models would win it.
- Comparing cost between the two suites.

## Decisions

**Tokens times list price.** Case cost is input tokens times input price plus output tokens times output price, taking the median across repeats.
- Long-horizon: the sum of case costs divided by the sum of changed lines, times 1,000.
- Breadth: the median case cost.

**OpenRouter prices for everyone.** One price source keeps rows comparable and gives self-hosted models a useful figure, since many readers will use the hosted version. Showing "local" or $0 was rejected because it hides that cost. A model without its own listing has a `priced_as` entry naming the listing used, for example `ukisai/Swift-Qwen4-35B-A3B` priced as `qwen/qwen4-35b-a3b`.

**A dated price file.** `results/prices.json` holds, per model, entries with a date, input price, output price and OpenRouter ID. A run uses the newest entry dated on or before the run, or the earliest entry if there is none. Entries are added, never edited, so a later price change cannot move a published cost. Fetching prices during `bench report` was rejected because it would break reproducibility.

**Changed lines from the corpus.** Added plus deleted lines from a git diff of `base/` against `changed/`. Published cases are immutable, so the count is stable.

**Best value.** A run is marked when no other run in its table has an equal or higher score at a lower cost, or a higher score at an equal cost. Unrounded values are compared.

## Risks / Trade-offs

- [Estimates ignore cache discounts, long-prompt surcharges and provider choice] → Label the columns as estimates and state this in the README. On 2026-12-15 the estimate for the round was within about 3% of OpenRouter's reported usage.
- [A fine-tune or quantised build may use different token counts from the listed model] → Tokens come from the build that ran; only the price is borrowed, and the report names the listing.
- [Older runs may predate the first recorded price] → They use the earliest entry, and the report shows its date.
- [A model may have left OpenRouter] → Show `—`, and leave the run out of best value.
