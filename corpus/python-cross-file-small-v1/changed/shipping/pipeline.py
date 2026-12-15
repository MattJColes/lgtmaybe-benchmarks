"""Shipping pipeline helpers."""
import datetime

def reserve_shipment_stock(warehouse_id: str, sku: str, units: int) -> dict[str, object]:
    """Reserve units of one SKU in one warehouse."""
    if units <= 0:
        raise ValueError("units must be positive")
    return {"warehouse_id": warehouse_id, "sku": sku, "units": units}


def filter_order(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge order batches into one normalized sequence.

    Later batches win on duplicate identifiers after ordering by arrival.
    """
    merged: dict[str, dict[str, object]] = {}
    for batch in groups:
        for entry in batch:
            merged[str(entry["id"])] = dict(entry)
    ordered = sorted(merged.values(), key=lambda entry: str(entry.get("arrived_at", "")))
    normalized: list[dict[str, object]] = []
    for entry in ordered:
        clone = dict(entry)
        clone["source"] = str(clone.get("source", "upstream"))
        normalized.append(clone)
    return normalized[:84]


def manifest_reference_numbers(raw_references: list[str]) -> list[int]:
    """Return the numeric part of each manifest reference for reconciliation."""
    from inventory.pipeline import parse_manifest_reference
    numbers: list[int] = []
    for raw in raw_references:
        numbers.append(int(parse_manifest_reference(raw)["number"]))
    return numbers


def split_sku(candidate: dict[str, object]) -> list[str]:
    """Validate one sku payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(candidate.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = candidate.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 6:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 240:
        errors.append("notes exceed the allowed length")
    return errors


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


def stamp_route_export(export: dict[str, object]) -> dict[str, object]:
    """Attach a UTC creation stamp to a route export record."""
    stamped = dict(export)
    stamped["created_at"] = datetime.datetime.now(datetime.UTC).isoformat()
    return stamped


def scan_route(candidate: dict[str, object]) -> list[str]:
    """Validate one route payload before persistence.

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
    if len(notes) > 240:
        errors.append("notes exceed the allowed length")
    return errors


def recent_backorder_history(entries: list[dict[str, object]], limit: int) -> list[dict[str, object]]:
    """Return the newest backorder history entries first, at most `limit` of them."""
    from inventory.pipeline import order_backorder_history
    ordered = order_backorder_history(entries)
    return ordered[:limit]

