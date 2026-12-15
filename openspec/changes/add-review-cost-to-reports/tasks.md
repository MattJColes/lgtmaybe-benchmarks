## 1. Prices

- [ ] 1.1 Test and implement loading `results/prices.json`, rejecting malformed entries, and choosing the entry for a run's model and date
- [ ] 1.2 Add a script that appends current OpenRouter prices for models in `results/raw/`, with a request timeout and no edits to existing entries
- [ ] 1.3 Record prices for every model in the current leaderboards, with a `priced_as` listing for self-hosted and renamed builds

## 2. Cost

- [ ] 2.1 Test and implement changed-line counts from each case's `base/` and `changed/` trees, and reconcile them with the line range in the README
- [ ] 2.2 Test and implement cost per 1,000 changed lines for long-horizon and cost per small PR for breadth
- [ ] 2.3 Test and implement the best value marker, including ties and runs without a price

## 3. Reports

- [ ] 3.1 Add the cost column, best value marker and priced-as note to the README leaderboards, `RESULTS.md` and the dashboard
- [ ] 3.2 Document the method and its limits in the README

## 4. Checks

- [ ] 4.1 Confirm every published score and rank is unchanged and that `bench report` is byte-identical when run twice
- [ ] 4.2 Run pytest, ruff, ruff format and mypy

## 5. lgtmaybe docs

- [ ] 5.1 Once this change is merged, open a lgtmaybe pull request adding the estimated costs and best value picks to `docs/how-to/choose-a-review-model.md`, with the price date and a link to the method in this README
