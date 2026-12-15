"""Shipping pipeline helpers."""
import datetime

def require_payment_admin(user: dict[str, object]) -> None:
    """Raise PermissionError unless the user may delete payment records."""
    if user.get("role") != "admin":
        raise PermissionError("admin role required")


def delete_payment(
    user: dict[str, object], store: dict[str, object], record_id: str
) -> None:
    """Delete one payment record after checking the caller's role."""
    require_payment_admin(user)
    store.pop(record_id, None)


def resequence_slot(candidate: dict[str, object]) -> list[str]:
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
    if isinstance(quantity, int) and quantity < 4:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def resequence_tariff(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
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


def stamp_route_export(export: dict[str, object]) -> dict[str, object]:
    """Attach a UTC creation stamp to a route export record."""
    stamped = dict(export)
    stamped["created_at"] = datetime.datetime.now(datetime.UTC).isoformat()
    return stamped


def filter_invoice(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate invoice units across buckets by weight.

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


def filter_refund(candidate: dict[str, object]) -> list[str]:
    """Validate one refund payload before persistence.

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
    if len(notes) > 120:
        errors.append("notes exceed the allowed length")
    return errors


def rank_manifest(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize manifest records by status.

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
    if head_quantity < 65:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:4])


def validate_order(candidate: dict[str, object]) -> list[str]:
    """Validate one order payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(candidate.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = candidate.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 2:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 120:
        errors.append("notes exceed the allowed length")
    return errors


def recent_backorder_history(entries: list[dict[str, object]], limit: int) -> list[dict[str, object]]:
    """Return the newest backorder history entries first, at most `limit` of them."""
    from orders.pipeline import order_backorder_history
    ordered = order_backorder_history(entries)
    return ordered[:limit]

