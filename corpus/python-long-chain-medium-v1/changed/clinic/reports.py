"""The manager's attendance report."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from clinic.attendance import clinician_rates, closed_visits, week_rows
from clinic.charts import make_chart
from clinic.clock import ClinicClock
from clinic.diary import Visit


def percent(share: float) -> float:
    return round(100 * share, 1)


def clinic_report(
    visits: Iterable[Visit], monday: date, weeks: int, clock: ClinicClock
) -> dict[str, object]:
    """Headline figures for the weeks, each clinician's share, and the charts below them.

    A visit counts once reception has recorded whether the patient came. The no-show percentage
    is out of all the visits counted.
    """
    closed = closed_visits(visits)
    rows = week_rows(closed, monday, weeks, clock)
    busy = make_chart("Visits", ((row.monday, row.visits) for row in rows))
    missed = make_chart("No-shows", ((row.monday, row.no_show) for row in rows))
    return {
        "visits": len(closed),
        "visits_per_week": round(busy.level, 1),
        "no_show_percent": percent(missed.level),
        "clinicians": {name: percent(rate) for name, rate in clinician_rates(closed).items()},
        "charts": [busy.as_data(), missed.as_data()],
    }
