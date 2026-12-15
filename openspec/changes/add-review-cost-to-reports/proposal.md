## Why

Reports rank models on quality alone, so a reader cannot see that two models with similar scores differ tenfold or more in price. Every raw result already stores input and output tokens, so an estimated review cost can be published without running anything again.

## What Changes

- The long-horizon leaderboard gains **cost per 1,000 changed lines**. The breadth leaderboard gains **cost per small PR**. Each suite gets the unit that suits its diff sizes.
- Every model is priced at its OpenRouter list price, including self-hosted models and runs made through other providers. A self-hosted or renamed build uses the OpenRouter listing of the model it is built from, and the report names that listing.
- Prices live in a dated file in the repository. Reports never fetch prices, so published costs change only when that file does.
- A **best value** marker shows runs that no other run in the same table beats on both score and cost.
- Cost never changes a score, a rank, or which runs appear.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark-scoring-reporting`: adds estimated review cost, its price source, and the best value marker to generated reports.

## Impact

- `src/lgtmaybe_bench/reporting.py`, a new price file, a small script that adds prices to it, the README methodology, and the generated README, `RESULTS.md` and dashboard.
- No raw result, corpus case, score or rank changes. No new runtime dependency.
- The lgtmaybe guide `docs/how-to/choose-a-review-model.md` gets the same estimates in the pull request that updates it for the 4.1.0 results, so its recommendations can weigh cost.
