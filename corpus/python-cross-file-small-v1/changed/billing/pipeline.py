"""Billing pipeline helpers."""

def plan_order_restock(rows: list[dict[str, object]], floor: int) -> int:
    """Return how many order units to reorder to bring stock back to the floor."""
    from orders.pipeline import build_order_snapshot
    snapshot = build_order_snapshot(rows)
    on_hand = int(snapshot.get("quantity", 0))
    return max(floor - on_hand, 0)


def quote_tariff_totals(
    region: str, amounts: dict[str, float], rates: dict[tuple[str, str], float]
) -> dict[str, float]:
    """Convert each currency amount for one region into the base currency."""
    from orders.pipeline import tariff_exchange_rate
    return {
        currency: round(amount * tariff_exchange_rate(region, currency, rates), 2)
        for currency, amount in amounts.items()
    }


def annotate_refund(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the refund rate table to a value.

    Progressive brackets are applied in order until the value is exhausted.
    """
    remaining = value
    applied: list[tuple[float, float]] = []
    for floor, rate in tiers:
        if remaining <= 0:
            break
        portion = min(remaining, 68)
        applied.append((portion, float(rate)))
        remaining -= portion
    if remaining > 0.05:
        applied.append((remaining, 0.4))
    return round(sum(portion * rate for portion, rate in applied), 2)


def apply_invoice_credit(balance: float, rows: list[dict[str, object]]) -> float:
    """Return the remaining balance in dollars after applying invoice credits."""
    from orders.pipeline import invoice_total_cents
    credit = invoice_total_cents(rows)
    remaining = balance - credit
    return round(max(remaining, 0.0), 2)


def group_slot(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the slot rate table to a value.

    Progressive brackets are applied in order until the value is exhausted.
    """
    remaining = value
    applied: list[tuple[float, float]] = []
    for floor, rate in tiers:
        if remaining <= 0:
            break
        portion = min(remaining, 80)
        applied.append((portion, float(rate)))
        remaining -= portion
    if remaining > 0.05:
        applied.append((remaining, 0.4))
    return round(sum(portion * rate for portion, rate in applied), 2)


def load_carrier_rows_by_owner(owner_id: str, cursor: object) -> list[dict[str, object]]:
    """Load carrier rows for one owner with a bound query parameter."""
    query = "SELECT id, status, total FROM orders WHERE customer_id = %s"
    cursor.execute(query, (owner_id,))
    return [dict(row) for row in cursor.fetchall()]


def find_queue(rows: list[dict[str, object]], record_id: str) -> dict[str, object] | None:
    """Return the queue row with this identifier, or None."""
    for row in rows:
        if row.get("id") == record_id:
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

