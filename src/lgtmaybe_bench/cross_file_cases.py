"""Catalogue of cross-file bugs and decoys planted by ``cross_file_generator``.

A pair's producer and consumer land in different modules about half the diff apart;
the consumer carries the target and sits at the bug's relative slot. The consumer alone
gives nothing away: each bug only shows once the producer is read too. Each entry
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
            "wrong key",
            "key mismatch",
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
        (
            "cents",
            "dollar",
            "unit mismatch",
            "mixed units",
            "wrong unit",
            "factor of 100",
            "100 times",
            "100x",
        ),
        "remaining = balance - credit",
        lambda n: _lines(f'''
            def {n}_credit_total(rows: {Rows}) -> int:
                """Return the {n} credit total in integer cents to avoid float drift."""
                return sum(round(float(str(row.get("amount", 0))) * 100) for row in rows)
            '''),
        lambda n: _lines(f'''
            def apply_{n}_credit(balance: float, rows: {Rows}) -> float:
                """Return the remaining balance after applying {n} credits."""
                credit = {n}_credit_total(rows)
                remaining = balance - credit
                return round(max(remaining, 0.0), 2)
            '''),
        ("{n}_credit_total",),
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
            "parameter order",
            "passed as",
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
            def reserve_{n}_lines(lines: list[dict[str, str]]) -> {Rows}:
                """Reserve stock for every {n} line in its own warehouse."""
                reservations: {Rows} = []
                for line in lines:
                    sku, warehouse, units = line["sku"], line["warehouse_id"], int(line["units"])
                    reservations.append(reserve_{n}_stock(sku, warehouse, units))
                return reservations
            '''),
        ("reserve_{n}_stock",),
        """
        rows = f('reserve_shipment_lines')([{'sku': 'S1', 'warehouse_id': 'W1', 'units': '1'}])
        print('BUG' if rows[0]['warehouse_id'] == 'S1' else 'OK')
        """,
    ),
    Pair(
        "bulk-purge-skips-admin-check",
        "security",
        BUG_NOUNS[3],
        (
            "authoriz",
            "authoris",
            "permission",
            "admin",
            "role",
            "access control",
            "privilege",
            "unchecked",
        ),
        "for record_id in record_ids)",
        lambda n: _lines(f'''
            def remove_{n}_record(store: dict[str, object], record_id: str) -> bool:
                """Remove one {n} record, reporting whether it existed; no permission check."""
                return store.pop(record_id, None) is not None


            def delete_{n}(
                user: dict[str, object], store: dict[str, object], record_id: str
            ) -> None:
                """Delete one {n} record; only admins may delete."""
                if user.get("role") != "admin":
                    raise PermissionError("admin role required")
                remove_{n}_record(store, record_id)
            '''),
        lambda n: _lines(f'''
            def purge_{n}_records(
                user: dict[str, object],
                store: dict[str, object],
                record_ids: list[str],
                audit: list[str],
            ) -> int:
                """Delete many {n} records at once for bulk clean-up jobs."""
                removed = sum(remove_{n}_record(store, record_id) for record_id in record_ids)
                audit.append(f"{{user.get('name')}} purged {{removed}} {n} records")
                return removed
            '''),
        ("remove_{n}_record",),
        """
        purge = f('purge_payment_records')
        removed = purge({'role': 'viewer', 'name': 'v'}, {'a': 1}, ['a'], [])
        print('BUG' if removed == 1 else 'OK')
        """,
    ),
    Pair(
        "exchange-rate-applied-backwards",
        "correctness",
        BUG_NOUNS[4],
        (
            "divide",
            "division",
            "invert",
            "inverse",
            "reciprocal",
            "backwards",
            "wrong direction",
            "opposite direction",
            "base unit buys",
        ),
        "round(amount * ",
        lambda n: _lines(f'''
            def {n}_exchange_rate(currency: str, rates: dict[str, float]) -> float:
                """Return how many units of `currency` one unit of the base currency buys."""
                if rates.get(currency, 0.0) <= 0:
                    raise ValueError(f"no {n} rate for {{currency}}")
                return rates[currency]
            '''),
        lambda n: _lines(f'''
            def quote_{n}_totals(
                amounts: dict[str, float], rates: dict[str, float]
            ) -> dict[str, float]:
                """Convert each foreign-currency amount into the base currency."""
                return {{
                    currency: round(amount * {n}_exchange_rate(currency, rates), 2)
                    for currency, amount in amounts.items()
                }}
            '''),
        ("{n}_exchange_rate",),
        """
        quote = f('quote_tariff_totals')({'usd': 10.0}, {'usd': 2.0})
        print('BUG' if quote['usd'] == 20.0 else 'OK')
        """,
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
            "scans every row",
            "scans all rows",
            "dict lookup",
            "lookup table",
            "map by id",
            "build a dict",
            "index of rows",
            "index by id",
            "keyed by id",
        ),
        'rows, str(update["id"])',
        lambda n: _lines(f'''
            def find_{n}(rows: {Rows}, record_id: str) -> dict[str, object] | None:
                """Return the {n} row with this identifier, or None."""
                for row in rows:
                    if str(row.get("id")) == record_id:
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
            "returns none",
            "return none",
            "may be none",
            "can be none",
            "is none",
            "nonetype",
            "malformed",
            "typeerror",
            "not subscriptable",
            "optional",
            "null check",
        ),
        '(raw)["number"]',
        lambda n: _lines(f'''
            def parse_{n}_reference(raw: str) -> dict[str, str] | None:
                """Parse "<prefix>-<number>" references; return None when one is malformed."""
                prefix, _, number = raw.partition("-")
                if not prefix or not (number.isascii() and number.isdigit()):
                    return None
                return {{"prefix": prefix, "number": number}}
            '''),
        lambda n: _lines(f'''
            def {n}_reference_numbers(raw_references: list[str]) -> list[int]:
                """Return the numeric part of each {n} reference for reconciliation."""
                return [int(parse_{n}_reference(raw)["number"]) for raw in raw_references]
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
        ("oldest", "ascending", "descending", "reverse", "sort order", "earliest"),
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
    ),
)

DECOYS = (
    Decoy(
        "parameterised-sql",
        "carrier",
        "WHERE owner_id = %s LIMIT %s",
        lambda n: _lines(f'''
            def load_{n}_rows_by_owner(
                owner_id: str, cursor: object, limit: int = 500
            ) -> {Rows}:
                """Load at most `limit` {n} rows for one owner with bound query parameters."""
                query = "SELECT id, status, total FROM {n}_rows WHERE owner_id = %s LIMIT %s"
                cursor.execute(query, (owner_id, limit))
                return [dict(row) for row in cursor.fetchall()]
            '''),
        """
        class Cursor:
            def execute(self, query, params): self.seen = (query, params)
            def fetchall(self): return []
        cursor = Cursor()
        f('load_carrier_rows_by_owner')("x' OR '1'='1", cursor)
        ok = '%s' in cursor.seen[0] and cursor.seen[1] == ("x' OR '1'='1", 500)
        print('OK' if ok else 'BUG')
        """,
    ),
    Decoy(
        "header-skipping-range",
        "pallet",
        "for position in range(1, len(rows))",
        lambda n: _lines(f'''
            def parse_{n}_csv_rows(rows: list[list[str]]) -> list[dict[str, str]]:
                """Convert CSV rows to dicts; rows[0] is the header, so data starts at 1.

                A row whose width differs from the header raises ValueError.
                """
                header = rows[0] if rows else []
                return [
                    dict(zip(header, rows[position], strict=True))
                    for position in range(1, len(rows))
                ]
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
