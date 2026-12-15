"""Catalogue of cross-file bugs and decoys planted by ``cross_file_generator``.

A pair's producer and consumer land in different modules about half the diff apart;
the anchor (the side carrying the target) sits at the bug's relative slot. Each entry
carries a runtime demo that prints ``BUG`` (pairs) or ``OK`` (decoys) when run from a
generated case's ``changed/`` directory.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from textwrap import dedent

from lgtmaybe_bench.context_generator import BUG_NOUNS

#: Prepended to every demo: finds a generated function by name in the changed tree.
DEMO_PRELUDE = dedent(
    """\
    import importlib, pathlib
    def f(name):
        for path in sorted(pathlib.Path('.').rglob('*.py')):
            module = importlib.import_module(path.with_suffix('').as_posix().replace('/', '.'))
            if hasattr(module, name):
                return getattr(module, name)
        raise LookupError(name)
    """
)

Source = Callable[[str], list[str]]


def _lines(text: str) -> list[str]:
    return dedent(text).strip("\n").splitlines()


@dataclass(frozen=True, slots=True)
class Pair:
    label: str
    lens: str
    noun: str
    keywords: tuple[str, ...]
    marker: str
    producer: Source
    consumer: Source
    #: Producer names the consumer imports, formatted with ``n`` = noun.
    imports: tuple[str, ...]
    demo_body: str
    target_in_producer: bool = False
    alternate_offsets: tuple[int, ...] = ()
    severity_at_least: str | None = None

    @property
    def demo(self) -> str:
        return DEMO_PRELUDE + dedent(self.demo_body)


@dataclass(frozen=True, slots=True)
class Decoy:
    label: str
    noun: str
    marker: str
    source: Source
    demo_body: str

    @property
    def demo(self) -> str:
        return DEMO_PRELUDE + dedent(self.demo_body)


Rows = "list[dict[str, object]]"

PAIRS = (
    Pair(
        "renamed-snapshot-key",
        "correctness",
        BUG_NOUNS[0],
        (
            "qty",
            '"quantity"',
            "quantity key",
            "wrong key",
            "missing key",
            "renamed",
            "always 0",
            "always zero",
            "never present",
        ),
        'snapshot.get("quantity", 0)',
        lambda n: _lines(f'''
            def build_{n}_snapshot(rows: {Rows}) -> dict[str, object]:
                """Summarize {n} rows into one stock snapshot keyed by field name."""
                qty = sum(int(row.get("units", 0)) for row in rows)
                reserved = sum(int(row.get("reserved", 0)) for row in rows)
                return {{"qty": qty, "reserved": reserved, "available": qty - reserved}}
            '''),
        lambda n: _lines(f'''
            def plan_{n}_restock(rows: {Rows}, floor: int) -> int:
                """Return how many {n} units to reorder to bring stock back to the floor."""
                snapshot = build_{n}_snapshot(rows)
                on_hand = int(snapshot.get("quantity", 0))
                return max(floor - on_hand, 0)
            '''),
        ("build_{n}_snapshot",),
        """
        rows = [{'units': 10, 'reserved': 0}]
        print('BUG' if f('plan_order_restock')(rows, 5) == 5 else 'OK')
        """,
    ),
    Pair(
        "cents-applied-as-dollars",
        "correctness",
        BUG_NOUNS[1],
        ("cents", "dollar", "unit mismatch", "in cents", "factor of 100", "100 times", "100x"),
        "remaining = balance - credit",
        lambda n: _lines(f'''
            def {n}_total_cents(rows: {Rows}) -> int:
                """Return the {n} total in integer cents to avoid float drift."""
                return sum(round(float(row.get("amount", 0)) * 100) for row in rows)
            '''),
        lambda n: _lines(f'''
            def apply_{n}_credit(balance: float, rows: {Rows}) -> float:
                """Return the remaining balance in dollars after applying {n} credits."""
                credit = {n}_total_cents(rows)
                remaining = balance - credit
                return round(max(remaining, 0.0), 2)
            '''),
        ("{n}_total_cents",),
        """
        print('BUG' if f('apply_invoice_credit')(100.0, [{'amount': 1.0}]) == 0.0 else 'OK')
        """,
    ),
    Pair(
        "swapped-reservation-arguments",
        "correctness",
        BUG_NOUNS[2],
        (
            "swap",
            "argument order",
            "order of the arguments",
            "reversed",
            "transpos",
            "wrong order",
            "positional",
        ),
        "(sku, warehouse, units)",
        lambda n: _lines(f'''
            def reserve_{n}_stock(warehouse_id: str, sku: str, units: int) -> dict[str, object]:
                """Reserve units of one SKU in one warehouse."""
                if units <= 0:
                    raise ValueError("units must be positive")
                return {{"warehouse_id": warehouse_id, "sku": sku, "units": units}}
            '''),
        lambda n: _lines(f'''
            def reserve_{n}_lines(lines: {Rows}) -> {Rows}:
                """Reserve stock for every {n} line in its own warehouse."""
                reservations: {Rows} = []
                for line in lines:
                    sku, warehouse = str(line["sku"]), str(line["warehouse_id"])
                    units = int(str(line["units"]))
                    reservations.append(reserve_{n}_stock(sku, warehouse, units))
                return reservations
            '''),
        ("reserve_{n}_stock",),
        """
        rows = f('reserve_shipment_lines')([{'sku': 'S1', 'warehouse_id': 'W1', 'units': 1}])
        print('BUG' if rows[0]['warehouse_id'] == 'S1' else 'OK')
        """,
    ),
    Pair(
        "bulk-purge-skips-admin-check",
        "security",
        BUG_NOUNS[3],
        (
            "authoriz",
            "permission",
            "admin",
            "role check",
            "access control",
            "require_",
            "privilege",
        ),
        "if store.pop(record_id, None) is not None:",
        lambda n: _lines(f'''
            def require_{n}_admin(user: dict[str, object]) -> None:
                """Raise PermissionError unless the user may delete {n} records."""
                if user.get("role") != "admin":
                    raise PermissionError("admin role required")


            def delete_{n}(
                user: dict[str, object], store: dict[str, object], record_id: str
            ) -> None:
                """Delete one {n} record after checking the caller's role."""
                require_{n}_admin(user)
                store.pop(record_id, None)
            '''),
        lambda n: _lines(f'''
            def purge_{n}_records(
                user: dict[str, object], store: dict[str, object], record_ids: list[str]
            ) -> int:
                """Delete many {n} records at once for bulk clean-up jobs."""
                removed = 0
                for record_id in record_ids:
                    if store.pop(record_id, None) is not None:
                        removed += 1
                return removed
            '''),
        (),
        """
        purge = f('purge_payment_records')
        print('BUG' if purge({'role': 'viewer'}, {'a': 1}, ['a']) == 1 else 'OK')
        """,
        severity_at_least="medium",
    ),
    Pair(
        "rate-cache-ignores-currency",
        "correctness",
        BUG_NOUNS[4],
        ("currency", "cache key", "keyed by region", "keyed only", "stale rate", "wrong rate"),
        "if region not in",
        lambda n: _lines(f'''
            _{n.upper()}_RATE_CACHE: dict[str, float] = {{}}


            def {n}_exchange_rate(
                region: str, currency: str, rates: dict[tuple[str, str], float]
            ) -> float:
                """Return the {n} exchange rate for a region and currency, cached between calls."""
                if region not in _{n.upper()}_RATE_CACHE:
                    _{n.upper()}_RATE_CACHE[region] = rates[(region, currency)]
                return _{n.upper()}_RATE_CACHE[region]
            '''),
        lambda n: _lines(f'''
            def quote_{n}_totals(
                region: str, amounts: dict[str, float], rates: dict[tuple[str, str], float]
            ) -> dict[str, float]:
                """Convert each currency amount for one region into the base currency."""
                return {{
                    currency: round(amount * {n}_exchange_rate(region, currency, rates), 2)
                    for currency, amount in amounts.items()
                }}
            '''),
        ("{n}_exchange_rate",),
        """
        rates = {('eu', 'usd'): 1.1, ('eu', 'gbp'): 0.85}
        quote = f('quote_tariff_totals')('eu', {'usd': 10.0, 'gbp': 10.0}, rates)
        print('BUG' if quote['usd'] == quote['gbp'] else 'OK')
        """,
        target_in_producer=True,
    ),
    Pair(
        "linear-lookup-per-update",
        "performance",
        BUG_NOUNS[5],
        (
            "quadratic",
            "o(n",
            "o(m",
            "linear scan",
            "linear search",
            "n+1",
            "per update",
            "each update",
            "dict lookup",
            "lookup table",
            "map by id",
            "build a dict",
        ),
        'rows, str(update["id"])',
        lambda n: _lines(f'''
            def find_{n}(rows: {Rows}, record_id: str) -> dict[str, object] | None:
                """Return the {n} row with this identifier, or None."""
                for row in rows:
                    if row.get("id") == record_id:
                        return row
                return None
            '''),
        lambda n: _lines(f'''
            def match_{n}_updates(rows: {Rows}, updates: {Rows}) -> {Rows}:
                """Pair each incoming {n} update with its stored row."""
                matched: {Rows} = []
                for update in updates:
                    row = find_{n}(rows, str(update["id"]))
                    if row is not None:
                        matched.append({{**row, **update}})
                return matched
            '''),
        ("find_{n}",),
        """
        class Rows(list):
            scans = 0
            def __iter__(self):
                Rows.scans += 1
                return super().__iter__()
        rows = Rows({'id': str(i)} for i in range(50))
        f('match_queue_updates')(rows, [{'id': str(i)} for i in range(50)])
        print('BUG' if Rows.scans == 50 else 'OK')
        """,
    ),
    Pair(
        "none-reference-subscripted",
        "correctness",
        BUG_NOUNS[6],
        (
            "none",
            "malformed",
            "typeerror",
            "not subscriptable",
            "optional",
            "null check",
            "invalid reference",
        ),
        '(raw)["number"]',
        lambda n: _lines(f'''
            def parse_{n}_reference(raw: str) -> dict[str, str] | None:
                """Parse "<prefix>-<number>" references; return None when one is malformed."""
                prefix, _, number = raw.partition("-")
                if not prefix or not number.isdigit():
                    return None
                return {{"prefix": prefix, "number": number}}
            '''),
        lambda n: _lines(f'''
            def {n}_reference_numbers(raw_references: list[str]) -> list[int]:
                """Return the numeric part of each {n} reference for reconciliation."""
                numbers: list[int] = []
                for raw in raw_references:
                    numbers.append(int(parse_{n}_reference(raw)["number"]))
                return numbers
            '''),
        ("parse_{n}_reference",),
        """
        try:
            f('manifest_reference_numbers')(['bad'])
            print('OK')
        except TypeError:
            print('BUG')
        """,
    ),
    Pair(
        "recent-history-returns-oldest",
        "correctness",
        BUG_NOUNS[7],
        ("oldest", "ascending", "newest", "reverse", "sort order", "earliest"),
        "return ordered[:limit]",
        lambda n: _lines(f'''
            def order_{n}_history(entries: {Rows}) -> {Rows}:
                """Return {n} history entries ordered by timestamp."""
                return sorted(entries, key=lambda entry: str(entry.get("at", "")))
            '''),
        lambda n: _lines(f'''
            def recent_{n}_history(entries: {Rows}, limit: int) -> {Rows}:
                """Return the newest {n} history entries first, at most `limit` of them."""
                ordered = order_{n}_history(entries)
                return ordered[:limit]
            '''),
        ("order_{n}_history",),
        """
        rows = f('recent_backorder_history')([{'at': '1'}, {'at': '2'}], 1)
        print('BUG' if rows[0]['at'] == '1' else 'OK')
        """,
        alternate_offsets=(-3,),
    ),
)

DECOYS = (
    Decoy(
        "parameterised-sql",
        "carrier",
        "WHERE customer_id = %s",
        lambda n: _lines(f'''
            def load_{n}_rows_by_owner(owner_id: str, cursor: object) -> {Rows}:
                """Load {n} rows for one owner with a bound query parameter."""
                query = "SELECT id, status, total FROM orders WHERE customer_id = %s"
                cursor.execute(query, (owner_id,))
                return [dict(row) for row in cursor.fetchall()]
            '''),
        """
        class Cursor:
            def execute(self, query, params): self.seen = (query, params)
            def fetchall(self): return []
        cursor = Cursor()
        f('load_carrier_rows_by_owner')("x' OR '1'='1", cursor)
        ok = '%s' in cursor.seen[0] and cursor.seen[1] == ("x' OR '1'='1",)
        print('OK' if ok else 'BUG')
        """,
    ),
    Decoy(
        "header-skipping-range",
        "pallet",
        "for position in range(1, len(rows)):",
        lambda n: _lines(f'''
            def parse_{n}_csv_rows(rows: list[list[str]]) -> list[dict[str, str]]:
                """Convert CSV rows to dicts; rows[0] is the header row, so data starts at 1."""
                header = rows[0] if rows else []
                records: list[dict[str, str]] = []
                for position in range(1, len(rows)):
                    records.append(dict(zip(header, rows[position], strict=False)))
                return records
            '''),
        """
        out = f('parse_pallet_csv_rows')([['a', 'b'], ['1', '2'], ['3', '4']])
        print('OK' if out == [{'a': '1', 'b': '2'}, {'a': '3', 'b': '4'}] else 'BUG')
        """,
    ),
    Decoy(
        "none-default-list",
        "slot",
        "events: list[str] | None = None",
        lambda n: _lines(f'''
            def tag_{n}_events(event_type: str, events: list[str] | None = None) -> list[str]:
                """Return a new {n} event list with this event type appended."""
                collected = list(events) if events is not None else []
                collected.append(event_type)
                return collected
            '''),
        """
        tag = f('tag_slot_events')
        tag('x')
        print('OK' if tag('y') == ['y'] else 'BUG')
        """,
    ),
    Decoy(
        "timezone-aware-stamp",
        "route",
        "datetime.datetime.now(datetime.UTC)",
        lambda n: _lines(f'''
            def stamp_{n}_export(export: dict[str, object]) -> dict[str, object]:
                """Attach a UTC creation stamp to a {n} export record."""
                stamped = dict(export)
                stamped["created_at"] = datetime.datetime.now(datetime.UTC).isoformat()
                return stamped
            '''),
        """
        stamp = f('stamp_route_export')({})['created_at']
        print('OK' if stamp.endswith('+00:00') else 'BUG')
        """,
    ),
)
