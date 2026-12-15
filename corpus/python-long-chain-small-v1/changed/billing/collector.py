"""Turns readings from the platform into usage events."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date

from billing.events import EventStore, StoreBusy, UsageEvent

RAW_PER_UNIT = {"api_calls": 1_000, "egress": 1_000_000_000, "storage": 1_024}


@dataclass(frozen=True, slots=True)
class Reading:
    """One project's counter for one meter on one day, as the platform reports it.

    The raw counter is calls made for api_calls, bytes sent for egress and KiB held for
    storage.
    """

    account_id: str
    project: str
    meter: str
    day: date
    raw: int


def units_of(reading: Reading) -> int:
    """Scale the platform's raw counter down to the units that are stored.

    Contracts bill every project and day by the started unit, so each reading rounds up.
    """
    return -(-reading.raw // RAW_PER_UNIT[reading.meter])


def to_event(reading: Reading) -> UsageEvent:
    return UsageEvent(
        id=uuid.uuid4().hex,
        account_id=reading.account_id,
        project=reading.project,
        meter=reading.meter,
        day=reading.day,
        units=units_of(reading),
    )


def collect(
    readings: Sequence[Reading],
    store: EventStore,
    *,
    attempts: int = 4,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Store a batch of readings, waiting out compaction between attempts."""
    for attempt in range(1, attempts):
        try:
            store.append(to_event(reading) for reading in readings)
        except StoreBusy:
            sleep(0.5 * 2**attempt)
        else:
            return
    store.append(to_event(reading) for reading in readings)
