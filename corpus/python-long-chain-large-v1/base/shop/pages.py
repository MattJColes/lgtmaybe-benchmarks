"""The pages customers see."""

from __future__ import annotations

from html import escape

from shop.money import format_pounds
from shop.page_cache import PageCache
from shop.prices import PriceList
from shop.products import ProductStore
from shop.stock import StockRoom

FEW_LEFT = 5


class UnknownCategory(Exception):
    """No product is listed in this category."""


def price_text(pence: int | None) -> str:
    return "Price on request" if pence is None else format_pounds(pence)


def stock_text(units: int) -> str:
    if units <= 0:
        return "Sold out"
    return f"Only {units} left" if units <= FEW_LEFT else "In stock"


class Pages:
    def __init__(
        self, products: ProductStore, prices: PriceList, stock: StockRoom, cache: PageCache
    ) -> None:
        self._products = products
        self._prices = prices
        self._stock = stock
        self._cache = cache

    def product(self, sku: str) -> str:
        return self._cache.fetch(f"product/{sku}", lambda: self._render_product(sku))

    def category(self, category: str) -> str:
        return self._cache.fetch(f"category/{category}", lambda: self._render_category(category))

    def _render_product(self, sku: str) -> str:
        product = self._products.get(sku)
        price = price_text(self._prices.current([sku]).get(sku))
        units = self._stock.levels([sku]).get(sku, 0)
        return (
            f"<h1>{escape(product.name)}</h1>"
            f"<p>{escape(product.description)}</p>"
            f"<p>{price}</p><p>{stock_text(units)}</p>"
        )

    def _render_category(self, category: str) -> str:
        products = self._products.in_category(category)
        if not products:
            raise UnknownCategory(category)
        skus = [product.sku for product in products]
        prices, levels = self._prices.current(skus), self._stock.levels(skus)
        items = "".join(
            f"<li>{escape(product.name)}: {price_text(prices.get(product.sku))},"
            f" {stock_text(levels.get(product.sku, 0))}</li>"
            for product in products
        )
        return f"<h1>{escape(category)}</h1><ul>{items}</ul>"
