"""Billing pipeline helpers."""
from orders.pipeline import build_order_snapshot
from orders.pipeline import invoice_credit_total

def plan_order_restock(rows: list[dict[str, object]], floor: int) -> int:
    """Return how many order units to reorder to bring stock back to the floor."""
    snapshot = build_order_snapshot(rows)
    on_hand = int(snapshot.get("quantity", 0))
    return max(floor - on_hand, 0)


def tariff_exchange_rate(currency: str, rates: dict[str, float]) -> float:
    """Return how many units of `currency` one unit of the base currency buys."""
    if rates.get(currency, 0.0) <= 0:
        raise ValueError(f"no tariff rate for {currency}")
    return rates[currency]


def annotate_refund(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the refund rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def apply_invoice_credit(balance: float, rows: list[dict[str, object]]) -> float:
    """Return the remaining balance after applying invoice credits."""
    credit = invoice_credit_total(rows)
    remaining = balance - credit
    return round(max(remaining, 0.0), 2)


def group_slot(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the slot rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def load_carrier_rows_by_owner(
    owner_id: str, cursor: object, limit: int = 500
) -> list[dict[str, object]]:
    """Load at most `limit` carrier rows for one owner with bound query parameters."""
    query = "SELECT id, status, total FROM carrier_rows WHERE owner_id = %s LIMIT %s"
    cursor.execute(query, (owner_id, limit))
    return [dict(row) for row in cursor.fetchall()]


def find_queue(rows: list[dict[str, object]], record_id: str) -> dict[str, object] | None:
    """Return the queue row with this identifier, or None."""
    for row in rows:
        if str(row.get("id")) == record_id:
            return row
    return None


def calculate_sku(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize sku records by status.

    Groups the entries by their status field and keeps the tallest buckets.
    """
    totals: dict[str, int] = {}
    for record in entries:
        status = str(record.get("status", "unknown"))
        totals[status] = totals.get(status, 0) + int(record.get("quantity", 0))
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
    if not ranked:
        return {}
    head_status, head_quantity = ranked[0]
    if head_quantity < 28:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:6])

