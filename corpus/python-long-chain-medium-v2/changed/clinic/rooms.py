"""Finds a room for a visit."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from clinic.catalogue import VisitNeeds
from clinic.diary import Visit


@dataclass(frozen=True, slots=True)
class Room:
    id: str
    features: frozenset[str] = frozenset()


def free_room(rooms: Iterable[Room], needs: VisitNeeds, busy: Iterable[Visit]) -> Room | None:
    """The plainest room that will do, so that better equipped ones stay free for others."""
    taken = {visit.room_id for visit in busy}
    suitable = [room for room in rooms if room.id not in taken and needs.features <= room.features]
    return min(suitable, key=lambda room: (len(room.features), room.id), default=None)


def place_visit(
    rooms: Iterable[Room],
    clinician_id: str,
    needs: VisitNeeds,
    start: datetime,
    gap: timedelta,
    visits: Sequence[Visit],
) -> Room | None:
    """Where the visit can be held, or None if the clinician or the rooms are busy.

    The gap is for the clinician to write up and get ready. A room needs none.
    """
    end = start + needs.duration
    for visit in visits:
        if visit.clinician_id == clinician_id and visit.overlaps(start - gap, end + gap):
            return None
    return free_room(rooms, needs, (visit for visit in visits if visit.overlaps(start, end)))
