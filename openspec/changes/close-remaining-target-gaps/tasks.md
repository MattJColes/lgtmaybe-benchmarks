## 1. Corpus

- [x] 1.1 Widen the weakened-test, one-use factory and long-horizon nested-loop targets in the unreferenced `-v3` cases.
- [x] 1.2 Add `github-actions-security-v3` and list it in `breadth-validated-v2`.

## 2. Verification

- [x] 2.1 Add tests for a low-severity weakened-test finding, a factory finding on its use site, a token finding on the trigger line and the new nested-loop phrasing; keep every keyword independent.
- [x] 2.2 Run pytest, ruff and mypy, and confirm `bench report` leaves every published metric unchanged.
