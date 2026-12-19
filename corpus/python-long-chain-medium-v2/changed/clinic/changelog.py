"""Remembers recent changes to the diary for the activity panel."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime

from clinic.clock import ClinicClock
from clinic.diary import Visit
from clinic.people import User
from clinic.serializers import visit_data

KEPT = 200


@dataclass(frozen=True, slots=True)
class Change:
    at: datetime
    by: str
    action: str
    details: dict[str, object]


class ChangeLog:
    """The latest changes, newest first."""

    def __init__(self, clock: ClinicClock) -> None:
        self._clock = clock
        self._changes: deque[Change] = deque(maxlen=KEPT)

    def record(self, user: User, action: str, visit: Visit, at: datetime) -> None:
        """Keep the visit as it is now, since later changes replace it in the diary."""
        details = visit_data(visit, self._clock)
        self._changes.appendleft(Change(at, user.id, action, details))

    def latest(self) -> list[Change]:
        return list(self._changes)
