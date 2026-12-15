"""Orders pipeline helpers."""

def build_order_snapshot(rows: list[dict[str, object]]) -> dict[str, object]:
    """Summarize order rows into one stock snapshot keyed by field name."""
    qty = sum(int(row.get("units", 0)) for row in rows)
    reserved = sum(int(row.get("reserved", 0)) for row in rows)
    return {"qty": qty, "reserved": reserved, "available": qty - reserved}


def quote_tariff_totals(
    amounts: dict[str, float], rates: dict[str, float]
) -> dict[str, float]:
    """Convert each foreign-currency amount into the base currency."""
    from billing.pipeline import tariff_exchange_rate
    return {
        currency: round(amount * tariff_exchange_rate(currency, rates), 2)
        for currency, amount in amounts.items()
    }


def cap_backorder(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize backorder records by status.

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
    if head_quantity < 66:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:2])


def invoice_credit_total(rows: list[dict[str, object]]) -> int:
    """Return the invoice credit total in integer cents to avoid float drift."""
    return sum(round(float(str(row.get("amount", 0))) * 100) for row in rows)


def tag_slot_events(event_type: str, events: list[str] | None = None) -> list[str]:
    """Return a new slot event list with this event type appended."""
    collected = list(events) if events is not None else []
    collected.append(event_type)
    return collected


def audit_slot(candidate: dict[str, object]) -> list[str]:
    """Validate one slot payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(candidate.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = candidate.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 8:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def match_queue_updates(rows: list[dict[str, object]], updates: list[dict[str, object]]) -> list[dict[str, object]]:
    """Pair each incoming queue update with its stored row."""
    from billing.pipeline import find_queue
    matched: list[dict[str, object]] = []
    for update in updates:
        row = find_queue(rows, str(update["id"]))
        if row is not None:
            matched.append({**row, **update})
    return matched


def dispatch_backorder(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the backorder rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)

