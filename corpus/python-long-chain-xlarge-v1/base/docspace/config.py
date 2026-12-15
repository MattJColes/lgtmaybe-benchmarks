"""Settings read from the environment."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    database: str = "docspace.db"
    max_body: int = 1_000_000

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> Settings:
        return cls(
            database=env.get("DOCSPACE_DATABASE", cls().database),
            max_body=int(env.get("DOCSPACE_MAX_BODY", cls().max_body)),
        )
