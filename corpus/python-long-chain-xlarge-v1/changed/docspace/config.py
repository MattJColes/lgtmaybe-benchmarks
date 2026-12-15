"""Settings read from the environment."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass


def parse_span(text: str) -> int:
    """Read a span of time such as "90m", "12h" or "7d"."""
    found = re.fullmatch(r"([1-9][0-9]{0,4})([mhd])", text.strip())
    if found is None:
        raise ValueError(f"{text!r} is not a span such as 90m, 12h or 7d")
    return int(found[1]) * {"m": 60, "h": 3_600, "d": 86_400}[found[2]]


@dataclass(frozen=True, slots=True)
class Settings:
    database: str = "docspace.db"
    max_body: int = 1_000_000
    link_lifetime: int = parse_span("7d")
    keep_days: int = 365
    quota_bytes: int = 5 * 1024**3

    def __post_init__(self) -> None:
        if self.keep_days < 1 or self.quota_bytes < 0 or self.max_body < 1:
            raise ValueError("keep_days, quota_bytes and max_body cannot be that small")

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Settings:
        usual = cls()
        link_lifetime = env.get("DOCSPACE_LINKS_LAST")
        return cls(
            database=env.get("DOCSPACE_DATABASE", usual.database),
            max_body=int(env.get("DOCSPACE_MAX_BODY", usual.max_body)),
            link_lifetime=parse_span(link_lifetime) if link_lifetime else usual.link_lifetime,
            keep_days=int(env.get("DOCSPACE_KEEP_DAYS", usual.keep_days)),
            quota_bytes=int(env.get("DOCSPACE_QUOTA_BYTES", usual.quota_bytes)),
        )
