"""Work that runs on a schedule."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from docspace.clock import Clock
from docspace.storage.database import Database

MINUTE = 60_000
HOUR = 60 * MINUTE
DAY = 24 * HOUR

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Job:
    name: str
    every: int
    run: Callable[[], int]


class JobRunner:
    """Runs each job when its time comes. A timer calls run_due every few seconds."""

    def __init__(self, db: Database, clock: Clock, jobs: Sequence[Job]) -> None:
        self._db = db
        self._clock = clock
        self._jobs = jobs

    def run_due(self) -> dict[str, int]:
        """Run what is due and return what each finished job counted.

        A start is written down before the job runs. One that fails is logged and waits for its
        next turn, so it neither stops the others nor runs again straight away.
        """
        rows = self._db.all("SELECT name, started_at FROM jobs")
        started = {row["name"]: row["started_at"] for row in rows}
        counts = {}
        for job in self._jobs:
            now = self._clock.now()
            if job.name in started and now - started[job.name] < job.every:
                continue
            self._db.run(
                "INSERT INTO jobs (name, started_at) VALUES (?, ?) "
                "ON CONFLICT (name) DO UPDATE SET started_at = excluded.started_at",
                job.name,
                now,
            )
            try:
                counts[job.name] = job.run()
            except Exception:
                logger.exception("job %s failed", job.name)
        return counts
