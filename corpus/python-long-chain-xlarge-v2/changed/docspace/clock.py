"""The time, in one replaceable place."""

from __future__ import annotations

import time


class Clock:
    def now(self) -> int:
        """The current time, as kept in every timestamp column."""
        return time.time_ns() // 1_000_000

    def after(self, span: int) -> int:
        """The time once a span has passed."""
        return self.now() + span

    def ago(self, span: int) -> int:
        """The time a span before now."""
        return self.now() - span
