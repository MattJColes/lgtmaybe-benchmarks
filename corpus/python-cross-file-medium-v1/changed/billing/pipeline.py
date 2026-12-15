"""Billing pipeline helpers."""
from pricing.pipeline import build_order_snapshot

def recent_backorder_history(entries: list[dict[str, object]], limit: int) -> list[dict[str, object]]:
    """Return the newest backorder history entries first, at most `limit` of them."""
    from orders.pipeline import order_backorder_history
    ordered = order_backorder_history(entries)
    return ordered[:limit]


def split_order(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate order units across buckets by weight.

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


def validate_sku(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate sku units across buckets by weight.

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


def validate_pallet(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate pallet units across buckets by weight.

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


def remove_payment_record(store: dict[str, object], record_id: str) -> bool:
    """Remove one payment record, reporting whether it existed; no permission check."""
    return store.pop(record_id, None) is not None


def delete_payment(
    user: dict[str, object], store: dict[str, object], record_id: str
) -> None:
    """Delete one payment record; only admins may delete."""
    if user.get("role") != "admin":
        raise PermissionError("admin role required")
    remove_payment_record(store, record_id)


def filter_consignment(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize consignment records by status.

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
    if head_quantity < 88:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:4])


def resequence_warehouse(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate warehouse units across buckets by weight.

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


def enrich_payment(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the payment rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def plan_order_restock(rows: list[dict[str, object]], floor: int) -> int:
    """Return how many order units to reorder to bring stock back to the floor."""
    snapshot = build_order_snapshot(rows)
    on_hand = int(snapshot.get("quantity", 0))
    return max(floor - on_hand, 0)

