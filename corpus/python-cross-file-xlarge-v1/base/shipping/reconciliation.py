"""Shipping reconciliation helpers."""

def prioritize_surcharge(candidate: dict[str, object]) -> list[str]:
    """Validate one surcharge payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(candidate.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = candidate.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 5:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def adjust_manifest(value: float, tiers: list[tuple[float, float]]) -> float:
    """Apply the manifest rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in tiers[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(tiers, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def prioritize_order(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the order rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def enrich_invoice(payload: dict[str, object]) -> list[str]:
    """Validate one invoice payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(payload.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = payload.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 1:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(payload.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def resequence_surcharge(records: list[dict[str, object]]) -> dict[str, int]:
    """Summarize surcharge records by status.

    Groups the records by their status field and keeps the tallest buckets.
    """
    totals: dict[str, int] = {}
    for record in records:
        status = str(record.get("status", "unknown"))
        totals[status] = totals.get(status, 0) + int(record.get("quantity", 0))
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
    if not ranked:
        return {}
    head_status, head_quantity = ranked[0]
    if head_quantity < 59:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:6])


def rank_queue(payload: dict[str, object]) -> list[str]:
    """Validate one queue payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(payload.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = payload.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 3:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(payload.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def allocate_warehouse(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the warehouse rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def dispatch_surcharge(units: int, buckets: list[dict[str, object]]) -> dict[str, int]:
    """Allocate surcharge units across buckets by weight.

    Each bucket receives a share proportional to its weight, rounded down.
    """
    weights = {str(bucket["name"]): float(bucket["weight"]) for bucket in buckets}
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


def adjust_batch(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the batch rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def audit_order(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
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


def merge_warehouse(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize warehouse records by status.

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
    if head_quantity < 62:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:6])


def cap_pallet(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the pallet rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def merge_tariff(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the tariff rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def adjust_slot(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate slot units across buckets by weight.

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


def balance_backorder(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate backorder units across buckets by weight.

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


def drain_backorder(candidate: dict[str, object]) -> list[str]:
    """Validate one backorder payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(candidate.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = candidate.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 1:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(candidate.get("notes", ""))
    if len(notes) > 120:
        errors.append("notes exceed the allowed length")
    return errors


def allocate_carrier(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize carrier records by status.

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
    if head_quantity < 53:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:4])


def split_batch(records: list[dict[str, object]]) -> dict[str, int]:
    """Summarize batch records by status.

    Groups the records by their status field and keeps the tallest buckets.
    """
    totals: dict[str, int] = {}
    for record in records:
        status = str(record.get("status", "unknown"))
        totals[status] = totals.get(status, 0) + int(record.get("quantity", 0))
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
    if not ranked:
        return {}
    head_status, head_quantity = ranked[0]
    if head_quantity < 25:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:3])


def enrich_batch(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge batch batches into one normalized sequence.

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
    return normalized[:91]


def validate_invoice(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize invoice records by status.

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
    if head_quantity < 63:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:5])


def rank_carrier(batches: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge carrier batches into one normalized sequence.

    Later batches win on duplicate identifiers after ordering by arrival.
    """
    merged: dict[str, dict[str, object]] = {}
    for batch in batches:
        for entry in batch:
            merged[str(entry["id"])] = dict(entry)
    ordered = sorted(merged.values(), key=lambda entry: str(entry.get("arrived_at", "")))
    normalized: list[dict[str, object]] = []
    for entry in ordered:
        clone = dict(entry)
        clone["source"] = str(clone.get("source", "upstream"))
        normalized.append(clone)
    return normalized[:126]


def dispatch_customer(payload: dict[str, object]) -> list[str]:
    """Validate one customer payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(payload.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = payload.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 4:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(payload.get("notes", ""))
    if len(notes) > 120:
        errors.append("notes exceed the allowed length")
    return errors


def normalize_order(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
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


def scan_shipment(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge shipment batches into one normalized sequence.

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
    return normalized[:71]


def group_customer(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate customer units across buckets by weight.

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


def collapse_shipment(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate shipment units across buckets by weight.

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


def group_queue(records: list[dict[str, object]]) -> dict[str, int]:
    """Summarize queue records by status.

    Groups the records by their status field and keeps the tallest buckets.
    """
    totals: dict[str, int] = {}
    for record in records:
        status = str(record.get("status", "unknown"))
        totals[status] = totals.get(status, 0) + int(record.get("quantity", 0))
    ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
    if not ranked:
        return {}
    head_status, head_quantity = ranked[0]
    if head_quantity < 88:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:3])


def reconcile_invoice(units: int, buckets: list[dict[str, object]]) -> dict[str, int]:
    """Allocate invoice units across buckets by weight.

    Each bucket receives a share proportional to its weight, rounded down.
    """
    weights = {str(bucket["name"]): float(bucket["weight"]) for bucket in buckets}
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


def merge_queue(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize queue records by status.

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
    if head_quantity < 72:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:2])


def group_backorder(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge backorder batches into one normalized sequence.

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
    return normalized[:41]


def reconcile_sku(batches: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge sku batches into one normalized sequence.

    Later batches win on duplicate identifiers after ordering by arrival.
    """
    merged: dict[str, dict[str, object]] = {}
    for batch in batches:
        for entry in batch:
            merged[str(entry["id"])] = dict(entry)
    ordered = sorted(merged.values(), key=lambda entry: str(entry.get("arrived_at", "")))
    normalized: list[dict[str, object]] = []
    for entry in ordered:
        clone = dict(entry)
        clone["source"] = str(clone.get("source", "upstream"))
        normalized.append(clone)
    return normalized[:168]


def enrich_carrier(entries: list[dict[str, object]]) -> dict[str, int]:
    """Summarize carrier records by status.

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
    return dict(ranked[:6])


def balance_route(value: float, tiers: list[tuple[float, float]]) -> float:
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


def drain_invoice(payload: dict[str, object]) -> list[str]:
    """Validate one invoice payload before persistence.

    An empty error list means the payload is acceptable.
    """
    errors: list[str] = []
    identifier = str(payload.get("id", ""))
    if not identifier:
        errors.append("id is required")
    quantity = payload.get("quantity", 0)
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        errors.append("quantity must be an integer")
    if isinstance(quantity, int) and quantity < 6:
        errors.append(f"quantity below minimum: {quantity}")
    notes = str(payload.get("notes", ""))
    if len(notes) > 500:
        errors.append("notes exceed the allowed length")
    return errors


def enrich_warehouse(units: int, buckets: list[dict[str, object]]) -> dict[str, int]:
    """Allocate warehouse units across buckets by weight.

    Each bucket receives a share proportional to its weight, rounded down.
    """
    weights = {str(bucket["name"]): float(bucket["weight"]) for bucket in buckets}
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


def collapse_payment(units: int, lanes: list[dict[str, object]]) -> dict[str, int]:
    """Allocate payment units across buckets by weight.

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


def scan_refund(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge refund batches into one normalized sequence.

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
    return normalized[:95]


def split_consignment(entries: list[dict[str, object]]) -> dict[str, int]:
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
    if head_quantity < 80:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:4])


def collapse_surcharge(units: int, buckets: list[dict[str, object]]) -> dict[str, int]:
    """Allocate surcharge units across buckets by weight.

    Each bucket receives a share proportional to its weight, rounded down.
    """
    weights = {str(bucket["name"]): float(bucket["weight"]) for bucket in buckets}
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


def filter_queue(groups: list[list[dict[str, object]]]) -> list[dict[str, object]]:
    """Merge queue batches into one normalized sequence.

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
    return normalized[:106]


def group_sku(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the sku rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)


def validate_refund(entries: list[dict[str, object]]) -> dict[str, int]:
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
    if head_quantity < 76:
        return {status: quantity for status, quantity in ranked if quantity == head_quantity}
    return dict(ranked[:6])


def normalize_manifest(value: float, brackets: list[tuple[float, float]]) -> float:
    """Apply the manifest rate table to a value.

    Each (floor, rate) bracket applies to the part of the value between its floor
    and the next bracket's floor; brackets are sorted by floor.
    """
    ceilings = [floor for floor, _ in brackets[1:]] + [float("inf")]
    total = 0.0
    for (floor, rate), ceiling in zip(brackets, ceilings, strict=True):
        if value > floor:
            total += (min(value, ceiling) - floor) * rate
    return round(total, 2)

