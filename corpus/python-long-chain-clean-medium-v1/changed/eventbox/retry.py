"""Decides what follows a failed attempt."""

from __future__ import annotations

import random
from collections.abc import Callable

from eventbox.transport import Outcome

# The wait after each failed attempt; one more attempt follows the last wait.
DELAYS = (30, 2 * 60, 10 * 60, 60 * 60, 6 * 60 * 60)
MAX_ATTEMPTS = len(DELAYS) + 1
# Adds up to a fifth, so that deliveries that failed together do not all return together.
JITTER = 0.2
MAX_RETRY_AFTER = 60 * 60
GONE = 410


def next_wait(
    attempts: int, outcome: Outcome, spread: Callable[[], float] = random.random
) -> float | None:
    """How many seconds to wait after this many attempts, or None to give up.

    A 410 asks us to stop. Other 4xx answers are retried, because they often come from a
    receiver's faulty release. A receiver can ask for a longer wait, up to an hour, but not
    for a shorter one.
    """
    if outcome.status == GONE or attempts >= MAX_ATTEMPTS:
        return None
    planned = DELAYS[attempts - 1] * (1 + JITTER * spread())
    return max(planned, min(outcome.retry_after or 0, MAX_RETRY_AFTER))
