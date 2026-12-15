## 1. Tests

- [x] 1.1 Write failing tests in `tests/test_corpus.py`: `breadth-validated-v2` lists `-v3` replacements in place of the 21 runtime-safety, efficiency-design and contract-evolution cases; each replacement's trees and metadata equal its predecessor's apart from its name and appended keywords; paraphrased findings from published runs match in `-v3` and not `-v2`; every `-v3` keyword keeps its target independent; verify they fail for the expected reason

## 2. Cases

- [x] 2.1 Add the 21 `-v3` cases with the appended keywords from design.md
- [x] 2.2 Point `corpus/suites/breadth-validated-v2.json` at them; verify 1.1 passes

## 3. Docs

- [x] 3.1 Update the `breadth-validated-v2` row in `README.md` and confirm `uv run bench report` leaves `README.md`, `RESULTS.md` and the dashboard byte-identical apart from that hand-written row

## 4. Integration Checks

- [x] 4.1 Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run mypy src`; confirm a clean result
- [x] 4.2 Run `npx -y @fission-ai/openspec@latest validate broaden-breadth-v2-keywords --strict`; confirm it passes
