## 1. Prices

- [x] 1.1 Test and implement loading `results/prices.json`, rejecting malformed entries, and choosing the entry for a run's model and date
- [x] 1.2 Add a script that appends current OpenRouter prices for models in `results/raw/`, with a request timeout and no edits to existing entries
- [x] 1.3 Record prices for every model in the current leaderboards, with a `priced_as` listing for self-hosted and renamed builds

## 2. Cost

- [x] 2.1 Test and implement changed-line counts from each case's `base/` and `changed/` trees, and reconcile them with the line range in the README
- [x] 2.2 Test and implement cost per 1,000 changed lines for long-horizon and cost per small PR for breadth
- [x] 2.3 Test and implement the best value marker, including ties and runs without a price

## 3. Reports

- [x] 3.1 Add cost and the listing it is priced as to the README leaderboards, `RESULTS.md` and the dashboard, with the best value marker in the README leaderboards
- [x] 3.2 Document the method and its limits in the README and the rule in `AGENTS.md`

## 4. Checks

- [x] 4.1 Confirm every published score and rank is unchanged and that `bench report` is byte-identical when run twice
- [x] 4.2 Run pytest, ruff, ruff format and mypy

## 5. lgtmaybe docs

- [ ] 5.1 In the lgtmaybe docs pull request for the 4.1.0 results, add the estimated costs and best value picks to `docs/how-to/choose-a-review-model.md`, with the price date and a link to the method in this README
