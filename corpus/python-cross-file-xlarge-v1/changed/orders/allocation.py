"""Orders allocation helpers."""
from audit.summaries import invoice_credit_total

def audit_tariff(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate tariff units across buckets by weight.

    Each bucket receives a share proportional to its weight, rounded down.
    """
    weights = {str(bucket["name"]): float(bucket["weight"]) for bucket in lanes}
    total_weight = sum(weights.values())
    allocation: dict[str, int] = {}
    if total_weight <= 0:
        return {bucket_name: 0 for bucket_name in weights}
    remaining = units
    for bucket_name, weight in sorted(weights.items()):
        share = int(units * weight / total_weight)
        allocation[bucket_name] = share
        remaining -= share
    if remaining > 0 and weights:
        first = min(sorted(weights))
        allocation[first] += remaining
    return allocation


def adjust_ledger(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize ledger records by status.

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
    if head_quantity < 85:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:6])


def enrich_queue(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate queue units across buckets by weight.

    Each bucket receives a share proportional to its weight, rounded down.
    """
    weights = {str(bucket["name"]): float(bucket["weight"]) for bucket in lanes}
    total_weight = sum(weights.values())
    allocation: dict[str, int] = {}
    if total_weight <= 0:
        return {bucket_name: 0 for bucket_name in weights}
    remaining = units
    for bucket_name, weight in sorted(weights.items()):
        share = int(units * weight / total_weight)
        allocation[bucket_name] = share
        remaining -= share
    if remaining > 0 and weights:
        first = min(sorted(weights))
        allocation[first] += remaining
    return allocation


def settle_slot(value: float, tiers: list[tuple[float, float]]) -> float:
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


def dispatch_payment(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize payment records by status.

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
    if head_quantity < 51:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:6])


def collapse_customer(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize customer records by status.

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
    if head_quantity < 61:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:4])


def apply_invoice_credit(balance: float, rows: list[dict[str, object]]) -> float:
    """Return the remaining balance after applying invoice credits."""
    credit = invoice_credit_total(rows)
    remaining = balance - credit
    return round(max(remaining, 0.0), 2)


def cap_ledger(candidate: dict[str, object]) -> list[str]:
    """Validate one ledger payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(candidate.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = candidate.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 9:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 240:
        errors.append("notes exceed the allowed length")
    return errors


def enrich_route(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the route rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)

