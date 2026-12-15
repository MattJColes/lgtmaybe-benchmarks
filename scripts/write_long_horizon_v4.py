"""Write ``case.json`` and the manifest for long-horizon-validated-v4.

Run with `uv run python scripts/write_long_horizon_v4.py` after editing a case. Cases are
immutable once a published result references them.
"""

from __future__ import annotations

import json
from pathlib import Path

from lgtmaybe_bench.long_horizon_v4.authoring import SUITE_ID, render_case
from lgtmaybe_bench.long_horizon_v4.suite import CASES


def main() -> None:
    corpus = Path(__file__).resolve().parents[1] / "corpus"
    for case in CASES:
        rendered = render_case(case, corpus / case.name / "changed")
        _write(corpus / case.name / "case.json", rendered)
    manifest = {"id": SUITE_ID, "cases": [case.name for case in CASES]}
    _write(corpus / "suites" / f"{SUITE_ID}.json", manifest)
    print(f"wrote {len(CASES)} cases and suites/{SUITE_ID}.json")


def _write(path: Path, data: dict[str, object]) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
