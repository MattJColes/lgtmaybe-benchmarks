"""Settings that come from the environment."""

from __future__ import annotations

import base64
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    database: Path
    # Webhook secrets are derived from this key, so changing it changes all of them.
    service_key: bytes = field(repr=False)


def load_settings(environ: Mapping[str, str]) -> Settings:
    encoded_key = _required(environ, "EVENTBOX_SERVICE_KEY")
    try:
        service_key = base64.b64decode(encoded_key, validate=True)
    except ValueError:
        raise ValueError("EVENTBOX_SERVICE_KEY is not valid base64") from None
    return Settings(Path(_required(environ, "EVENTBOX_DATABASE")), service_key)


def _required(environ: Mapping[str, str], name: str) -> str:
    value = environ.get(name)
    if not value:
        raise ValueError(f"{name} is not set")
    return value
