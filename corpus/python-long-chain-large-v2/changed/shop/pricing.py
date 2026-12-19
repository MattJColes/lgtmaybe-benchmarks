"""Keeps selling prices in step with what suppliers charge."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from decimal import ROUND_CEILING, Decimal

from shop.offers import Offer, OfferStore
from shop.prices import PriceList
from shop.rates import RateStore

MAX_MARKUP = 1_000


class MarkupStore:
    """The products priced from their cost, and the percentage added to it."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def set(self, sku: str, percent: int) -> None:
        if not 0 <= percent <= MAX_MARKUP:
            raise ValueError(f"a markup is between 0 and {MAX_MARKUP} percent")
        self._db.execute(
            "INSERT INTO markups (sku, percent) VALUES (?, ?)"
            " ON CONFLICT (sku) DO UPDATE SET percent = excluded.percent",
            (sku, percent),
        )

    def remove(self, sku: str) -> None:
        self._db.execute("DELETE FROM markups WHERE sku = ?", (sku,))

    def among(self, skus: Iterable[str]) -> dict[str, int]:
        rows = self._db.execute(
            "SELECT sku, percent FROM markups WHERE sku IN (SELECT value FROM json_each(?))",
            (json.dumps(list(skus)),),
        )
        return {row["sku"]: row["percent"] for row in rows}

    def all(self) -> dict[str, int]:
        rows = self._db.execute("SELECT sku, percent FROM markups")
        return {row["sku"]: row["percent"] for row in rows}


def cost_here(offer: Offer, rates: Mapping[str, Decimal]) -> Decimal:
    """What an offer costs the shop in its own currency, before rounding."""
    return offer.cost * rates[offer.currency]


def selling_price(cost: Decimal, markup: int) -> int:
    """Add the markup, rounding up so the shop never earns less than it."""
    return int((cost * (100 + markup) / 100).to_integral_value(ROUND_CEILING))


class Repricer:
    def __init__(
        self, offers: OfferStore, rates: RateStore, markups: MarkupStore, prices: PriceList
    ) -> None:
        self._offers = offers
        self._rates = rates
        self._markups = markups
        self._prices = prices

    def run(self, skus: Iterable[str], revision: int) -> set[str]:
        """Reprice those of the products that have a markup."""
        return self._reprice(self._markups.among(skus), revision)

    def run_all(self, revision: int) -> set[str]:
        return self._reprice(self._markups.all(), revision)

    def _reprice(self, markups: Mapping[str, int], revision: int) -> set[str]:
        """Price from the cheapest offer, whether or not its supplier has stock today.

        Returns the products left at their old price because no offer is in a currency with
        a rate.
        """
        offers, rates = self._offers.for_products(markups), self._rates.current()
        prices, unpriced = {}, set()
        for sku, markup in markups.items():
            costs = [cost_here(o, rates) for o in offers.get(sku, ()) if o.currency in rates]
            if costs:
                prices[sku] = selling_price(min(costs), markup)
            else:
                unpriced.add(sku)
        current = self._prices.current(prices)
        changed = {sku: pence for sku, pence in prices.items() if current.get(sku) != pence}
        self._prices.set_many(changed, revision)
        return unpriced
