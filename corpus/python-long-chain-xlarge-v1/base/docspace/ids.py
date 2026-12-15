"""Identifiers for stored records."""

from __future__ import annotations

import uuid


def new_id() -> str:
    """An id that is unique across every table, so folders and documents never share one."""
    return uuid.uuid4().hex
