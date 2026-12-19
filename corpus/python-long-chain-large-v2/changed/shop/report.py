"""Plain-text reports for the staff who deal with suppliers."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date

from shop.images import Copied
from shop.importer import ImportResult
from shop.money import format_amount
from shop.offers import Offer
from shop.purchasing import Arrival
from shop.suppliers import Supplier

SHOWN = 20
LOW_QUANTITY = 5


def shortened(items: Sequence[str]) -> list[str]:
    """The first lines of a long list, and how many were left out."""
    extra = len(items) - SHOWN
    return [*items[:SHOWN], f"and {extra} more"] if extra > 0 else list(items)


def import_report(result: ImportResult) -> str:
    lines = [
        f"{result.file_name}: {result.rows} rows read, {result.skipped} read before",
        f"{len(result.updated)} products updated",
    ]
    if result.problems:
        lines.append(f"{len(result.problems)} rows could not be used:")
        lines += shortened([f"row {item.row}: {item.reason}" for item in result.problems])
    if result.unpriced:
        lines.append(f"No exchange rate, price left as it was: {_names(result.unpriced)}")
    lines += next_steps(result)
    return "\n".join(lines)


def next_steps(result: ImportResult) -> list[str]:
    if not result.drafted:
        return []
    return [
        f"{len(result.drafted)} codes are not linked to a product: {_names(result.drafted)}",
        "Accept or link them, then import this file again to bring in their cost and stock.",
    ]


def _names(items: Iterable[str]) -> str:
    return ", ".join(shortened(sorted(items)))


def image_report(copied: Copied) -> str:
    lines = [f"{copied.images} pictures copied"]
    if copied.failed:
        lines.append(f"{len(copied.failed)} pictures failed:")
        lines += shortened(list(copied.failed))
    return "\n".join(lines)


def running_low(offers: Iterable[Offer]) -> list[str]:
    """Products the supplier has nearly sold out of."""
    return [
        f"{offer.sku} ({offer.code}): {offer.quantity} left"
        for offer in offers
        if 0 <= offer.quantity < LOW_QUANTITY
    ]


def next_due(arrivals: Iterable[Arrival]) -> dict[str, date]:
    """The day each product is next restocked."""
    due: dict[str, date] = {}
    for arrival in arrivals:
        due[arrival.sku] = min(arrival.due, due.get(arrival.sku, arrival.due))
    return due


def committed(arrivals: Iterable[Arrival]) -> int:
    """What the shop will owe once everything on order has come."""
    return sum(arrival.quantity * arrival.unit_cost for arrival in arrivals)


def supplier_report(
    supplier: Supplier, offers: Sequence[Offer], arrivals: Sequence[Arrival]
) -> str:
    """Where the shop stands with one supplier."""
    lines = [f"{supplier.name}: {len(offers)} offers"]
    if low := running_low(offers):
        lines += ["Running low:", *shortened(low)]
    if arrivals:
        lines.append(f"On order: {format_amount(committed(arrivals), supplier.currency)}")
        expected = sorted(next_due(arrivals).items(), key=lambda item: (item[1], item[0]))
        lines += shortened([f"{sku} due {day.isoformat()}" for sku, day in expected])
    return "\n".join(lines)
