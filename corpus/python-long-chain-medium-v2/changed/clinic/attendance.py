"""Counts who came to their visits."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from clinic.clock import ClinicClock
from clinic.diary import Status, Visit


@dataclass(frozen=True, slots=True)
class WeekRow:
    """A week's visits. The no-show figure is None for a week without any."""

    monday: date
    visits: int
    no_show: float | None


def closed_visits(visits: Iterable[Visit]) -> list[Visit]:
    """Visits that reception has marked as attended or missed."""
    return [visit for visit in visits if visit.status in (Status.ATTENDED, Status.MISSED)]


def count_missed(visits: Iterable[Visit]) -> int:
    return sum(visit.status is Status.MISSED for visit in visits)


def week_rows(
    closed: Iterable[Visit], monday: date, weeks: int, clock: ClinicClock
) -> list[WeekRow]:
    """A row for each week from the given Monday, quiet ones included."""
    groups: dict[int, list[Visit]] = defaultdict(list)
    for visit in closed:
        groups[(clock.day(visit.start) - monday).days // 7].append(visit)
    rows = []
    for number in range(weeks):
        group = groups[number]
        no_show = count_missed(group) / len(group) if group else None
        rows.append(WeekRow(monday + timedelta(weeks=number), len(group), no_show))
    return rows


def clinician_rates(closed: Sequence[Visit]) -> dict[str, float]:
    """The share of each clinician's visits that were missed."""
    groups: dict[str, list[Visit]] = defaultdict(list)
    for visit in closed:
        groups[visit.clinician_id].append(visit)
    return {name: count_missed(group) / len(group) for name, group in sorted(groups.items())}
