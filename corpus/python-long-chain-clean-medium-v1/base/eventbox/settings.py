"""Settings that come from the environment."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    database: Path


def load_settings(environ: Mapping[str, str]) -> Settings:
    return Settings(database=Path(_required(environ, "EVENTBOX_DATABASE")))


def _required(environ: Mapping[str, str], name: str) -> str:
    value = environ.get(name)
    if not value:
        raise ValueError(f"{name} is not set")
    return value
