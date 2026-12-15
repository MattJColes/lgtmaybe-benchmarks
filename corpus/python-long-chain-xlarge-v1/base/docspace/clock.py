"""The time, in one replaceable place."""

from __future__ import annotations

import time


class Clock:
    def now(self) -> int:
        """The current time, as kept in every timestamp column."""
        return int(time.time() * 1000)
