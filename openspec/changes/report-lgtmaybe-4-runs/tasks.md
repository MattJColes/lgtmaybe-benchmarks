## 1. Reporting

- [x] 1.1 Add a test that `bench report` writes only lgtmaybe 4.x runs to `README.md` and `RESULTS.md` while the dashboard keeps all runs.
- [x] 1.2 Filter runs by lgtmaybe major version before rendering Markdown.
- [x] 1.3 Update the hand-written README text to describe only the 4.x suites.

## 2. Results

- [ ] 2.1 Record canonical lgtmaybe 4.0.0 runs on `breadth-validated-v2` and `long-horizon-validated-v2`.
- [x] 2.2 Regenerate `README.md`, `RESULTS.md` and `dashboard/` with `bench report`.

## 3. Verification

- [x] 3.1 Run pytest, ruff, and mypy in the project virtual environment.
