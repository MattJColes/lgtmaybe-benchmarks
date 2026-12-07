## 1. Behavioural coverage

- [x] 1.1 Write failing tests: a lens truncated then recovered counts as complete; a lens with only failed calls counts as incomplete; reflection stays excluded; the stderr `provider call` fallback still works; unknown stays `None`.
- [x] 1.2 Write failing reporting tests: a recovered lens no longer scales the score down, and call completeness is still reported beside it.

## 2. Scoring and reporting

- [x] 2.1 Implement `lens_completeness` sharing one call source with `call_completeness`.
- [x] 2.2 Scale both suites by lens completeness and carry call completeness into dashboard data, `RESULTS.md`, the dashboard table, and diagnostic comparisons.
- [x] 2.3 Update README score text and add a dated note on the score change.

## 3. Regeneration and verification

- [x] 3.1 Run pytest, ruff lint, and mypy in the project virtual environment.
- [x] 3.2 Regenerate README.md, RESULTS.md, and the dashboard with `uv run bench report`, confirm `results/raw/` is untouched, and confirm only completeness-scaled scores and ordering changed.
