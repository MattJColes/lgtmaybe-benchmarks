"""Orders pipeline helpers."""
from billing.pipeline import remove_payment_record

def enrich_order(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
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
    return normalized[:172]


def parse_pallet_csv_rows(rows: list[list[str]]) -> list[dict[str, str]]:
    """Convert CSV rows to dicts; rows[0] is the header, so data starts at 1.

    A row whose width differs from the header raises ValueError.
    """
    header = rows[0] if rows else []
    return [
        dict(zip(header, rows[position], strict=True))
        for position in range(1, len(rows))
    ]


def order_backorder_history(entries: list[dict[str, object]]) -> list[dict[str, object]]:
    """Return backorder history entries ordered by timestamp."""
    return sorted(entries, key=lambda entry: str(entry.get("at", "")))


def parse_manifest_reference(raw: str) -> dict[str, str] | None:
    """Parse "<prefix>-<number>" references; return None when one is malformed."""
    prefix, _, number = raw.partition("-")
    if not prefix or not (number.isascii() and number.isdigit()):
        return None
    return {"prefix": prefix, "number": number}


def filter_payment(candidate: dict[str, object]) -> list[str]:
    """Validate one payment payload before persistence.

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
    if len(notes) > 240:
        errors.append("notes exceed the allowed length")
    return errors


def merge_tariff(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge tariff batches into one normalized sequence.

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
    return normalized[:112]


def summarize_order(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the order rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def purge_payment_records(
    user: dict[str, object],
    store: dict[str, object],
    record_ids: list[str],
    audit: list[str],
) -> int:
    """Delete many payment records at once for bulk clean-up jobs."""
    removed = sum(remove_payment_record(store, record_id) for record_id in record_ids)
    audit.append(f"{user.get('name')} purged {removed} payment records")
    return removed


def dispatch_refund(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize refund records by status.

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
    if head_quantity < 44:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:3])

