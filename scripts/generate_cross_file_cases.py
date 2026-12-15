"""One-shot builder for the long-horizon-validated-v3 corpus suite.

Run with `uv run python scripts/generate_cross_file_cases.py`. Generated cases are
immutable corpus artefacts; this script never runs as part of a benchmark.
"""

from __future__ import annotations

from pathlib import Path

from lgtmaybe_bench.cross_file_generator import CASE_SPECS, SUITE_ID, generate_suite


def main() -> None:
    root = Path(__file__).resolve().parents[1] / "corpus"
    generate_suite(root)
    print(f"wrote {len(CASE_SPECS)} cases and suites/{SUITE_ID}.json under {root}")


if __name__ == "__main__":
    main()
