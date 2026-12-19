"""Request handlers for the shop and its staff."""

from __future__ import annotations

import sqlite3

from shop.db import start_revision
from shop.page_cache import PageCache
from shop.pages import Pages
from shop.price_log import PriceLog
from shop.prices import PriceList
from shop.products import Product, ProductStore
from shop.staff import Staff
from shop.stock import StockRoom


class Shop:
    def __init__(self, db: sqlite3.Connection, staff: Staff) -> None:
        self._db = db
        self._staff = staff
        self._cache = PageCache()
        self._products = ProductStore(db)
        self._price_log = PriceLog(db)
        self._prices = PriceList(db, self._price_log, self._cache)
        self._stock = StockRoom(db, self._cache)
        self._pages = Pages(self._products, self._prices, self._stock, self._cache)

    def product_page(self, sku: str) -> str:
        return self._pages.product(sku)

    def category_page(self, category: str) -> str:
        return self._pages.category(category)

    def add_product(self, user: str, product: Product) -> None:
        self._staff.require(user)
        with self._db:
            self._products.add(product)
        self._cache.drop(f"category/{product.category}")

    def change_price(self, user: str, sku: str, pence: int) -> None:
        self._staff.require(user)
        product = self._products.get(sku)
        with self._db:
            self._prices.set(product, pence, start_revision(self._db, user))

    def change_stock(self, user: str, sku: str, quantity: int) -> None:
        self._staff.require(user)
        product = self._products.get(sku)
        with self._db:
            self._stock.set_level(product, quantity, start_revision(self._db, user))

    def price_history(self, user: str, sku: str) -> list[tuple[str, int]]:
        self._staff.require(user)
        return self._price_log.history(sku)
