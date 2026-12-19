"""What a person may do with a folder or document."""

from __future__ import annotations

from enum import IntEnum


class Role(IntEnum):
    """Each role includes everything the lower ones allow."""

    READER = 1
    EDITOR = 2
    OWNER = 3
