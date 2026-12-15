"""Record today's OpenRouter list price for every benchmarked model in results/prices.json.

A listing gets a new dated entry only when its price has changed; recorded entries are kept.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from lgtmaybe_bench.costs import PRICES_PATH

ROOT = Path(__file__).resolve().parents[1]
MODELS_URL = "https://openrouter.ai/api/v1/models"


def main() -> None:
    path = ROOT / PRICES_PATH
    book = json.loads(path.read_text(encoding="utf-8"))
    with urllib.request.urlopen(MODELS_URL, timeout=30) as response:
        listed = {model["id"]: model["pricing"] for model in json.load(response)["data"]}
    benchmarked = {
        json.loads(raw.read_text(encoding="utf-8"))["configuration"]["model"]
        for raw in (ROOT / "results" / "raw").glob("*.json")
    } | set(book["priced_as"])
    today = datetime.now(UTC).date().isoformat()
    for listing in sorted({book["priced_as"].get(model, model) for model in benchmarked}):
        if listing not in listed:
            print(f"no OpenRouter listing: {listing}")
            continue
        entry = {
            "date": today,
            "input_per_million": round(float(listed[listing]["prompt"]) * 1_000_000, 6),
            "output_per_million": round(float(listed[listing]["completion"]) * 1_000_000, 6),
        }
        entries = book["prices"].setdefault(listing, [])
        if entries and (entries[-1]["date"] == today or entries[-1] | {"date": today} == entry):
            continue
        entries.append(entry)
    path.write_text(json.dumps(book, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
