"""Exchange rates from the bank's daily sheet."""

from __future__ import annotations

import csv
import re
import sqlite3
from collections.abc import Mapping
from decimal import Decimal

from shop.money import MINOR_DIGITS, SHOP_CURRENCY

NUMBER = re.compile(r"[0-9]{1,9}(\.[0-9]{1,9})?")


def parse_rates(sheet: str) -> dict[str, Decimal]:
    """Read the rows for the currencies the shop buys in.

    The sheet has the columns currency, units and pounds.
    """
    try:
        rows = list(csv.DictReader(sheet.splitlines()))
    except csv.Error as error:
        raise ValueError(f"not a CSV sheet: {error}") from error
    rates = {}
    for row in rows:
        currency = row.get("currency")
        if currency not in MINOR_DIGITS or currency == SHOP_CURRENCY:
            continue
        rates[currency] = _positive(row.get("pounds")) / _positive(row.get("units"))
    if not rates:
        raise ValueError("the sheet has no currency the shop buys in")
    return rates


def _positive(text: str | None) -> Decimal:
    if text is None or not NUMBER.fullmatch(text.strip()) or not Decimal(text):
        raise ValueError(f"{text!r} is not a number above zero")
    return Decimal(text)


class RateStore:
    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def replace(self, rates: Mapping[str, Decimal]) -> None:
        """Switch to a new sheet. Currencies it leaves out have no rate until it returns."""
        self._db.execute("DELETE FROM rates")
        self._db.executemany(
            "INSERT INTO rates (currency, rate) VALUES (?, ?)",
            [(currency, str(rate)) for currency, rate in rates.items()],
        )

    def current(self) -> dict[str, Decimal]:
        rows = self._db.execute("SELECT currency, rate FROM rates")
        return {SHOP_CURRENCY: Decimal(1)} | {r["currency"]: Decimal(r["rate"]) for r in rows}
