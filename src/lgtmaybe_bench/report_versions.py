"""Choose which recorded lgtmaybe versions the Markdown reports cover."""

from __future__ import annotations

import re
from typing import Any

REPORTED_LGTMAYBE_MAJOR = 4


def reported_version(raw: dict[str, Any]) -> bool:
    """True when the run used lgtmaybe at or above the reported major version."""
    match = re.match(r"lgtmaybe v?(\d+)\.", str(raw.get("lgtmaybe_version", "")))
    return match is not None and int(match.group(1)) >= REPORTED_LGTMAYBE_MAJOR
