"""Data for the charts on the manager's page."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from statistics import fmean


@dataclass(frozen=True, slots=True)
class Chart:
    title: str
    points: tuple[tuple[date, float], ...]

    @property
    def level(self) -> float:
        """Where to draw the dashed line across the chart."""
        return fmean(value for _, value in self.points) if self.points else 0.0

    def as_data(self) -> dict[str, object]:
        points = [{"week": week.isoformat(), "value": value} for week, value in self.points]
        return {"title": self.title, "points": points, "line": self.level}


def make_chart(title: str, values: Iterable[tuple[date, float | None]]) -> Chart:
    """A chart with a point for each week that has a value."""
    return Chart(title, tuple((week, value) for week, value in values if value is not None))
