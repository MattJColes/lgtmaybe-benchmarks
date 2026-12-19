"""How many units of a product customers can order."""

from __future__ import annotations

from collections.abc import Sequence

from shop.offers import OfferStore
from shop.stock import StockRoom


class Availability:
    """Adds what suppliers will send on request to what is on the shop's shelves."""

    def __init__(self, stock: StockRoom, offers: OfferStore) -> None:
        self._stock = stock
        self._offers = offers

    def units(self, skus: Sequence[str]) -> dict[str, int]:
        units = dict.fromkeys(skus, 0) | self._stock.levels(skus)
        for sku, quantity in self._offers.quantities(skus):
            units[sku] += quantity
        return units
