"""Inventory pipeline helpers."""

def reserve_shipment_lines(lines: list[dict[str, object]]) -> list[dict[str, object]]:
    """Reserve stock for every shipment line in its own warehouse."""
    from shipping.pipeline import reserve_shipment_stock
    reservations: list[dict[str, object]] = []
    for line in lines:
        sku, warehouse = str(line["sku"]), str(line["warehouse_id"])
        units = int(str(line["units"]))
        reservations.append(reserve_shipment_stock(sku, warehouse, units))
    return reservations


def normalize_refund(candidate: dict[str, object]) -> list[str]:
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
    if isinstance(quantity, int) and quantity < 4:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def parse_manifest_reference(raw: str) -> dict[str, str] | None:
    """Parse "<prefix>-<number>" references; return None when one is malformed."""
    prefix, _, number = raw.partition("-")
    if not prefix or not number.isdigit():
        return None
    return {"prefix": prefix, "number": number}


def audit_pallet(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge pallet batches into one normalized sequence.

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
    return normalized[:170]


def purge_payment_records(
    user: dict[str, object], store: dict[str, object], record_ids: list[str]
) -> int:
    """Delete many payment records at once for bulk clean-up jobs."""
    removed = 0
    for record_id in record_ids:
        if store.pop(record_id, None) is not None:
            removed += 1
    return removed


def annotate_batch(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize batch records by status.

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
    if head_quantity < 90:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:5])


def parse_pallet_csv_rows(rows: list[list[str]]) -> list[dict[str, str]]:
    """Convert CSV rows to dicts; rows[0] is the header row, so data starts at 1."""
    header = rows[0] if rows else []
    records: list[dict[str, str]] = []
    for position in range(1, len(rows)):
        records.append(dict(zip(header, rows[position], strict=False)))
    return records


def order_backorder_history(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    """Return backorder history entries ordered by timestamp."""
    return sorted(entries, key=lambda entry: str(entry.get("at", "")))

