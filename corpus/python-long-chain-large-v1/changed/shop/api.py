"""Request handlers for the shop's pages and the staff who run its catalogue."""

from __future__ import annotations

from shop.availability import Availability
from shop.db import start_revision
from shop.pages import Pages
from shop.products import Product
from shop.rates import parse_rates
from shop.services import Services
from shop.stock_count import read_stock_count, save_stock_count


class Shop:
    def __init__(self, services: Services) -> None:
        self._db = services.db
        self._staff = services.staff
        self._cache = services.cache
        self._products = services.products
        self._prices = services.prices
        self._price_log = services.price_log
        self._stock = services.stock
        self._rates = services.rates
        self._markups = services.markups
        self._repricer = services.repricer
        self._pages = Pages(
            services.products,
            services.prices,
            Availability(services.stock, services.offers),
            services.images,
            services.cache,
        )

    def product_page(self, sku: str) -> str:
        return self._pages.product(sku)

    def category_page(self, category: str) -> str:
        return self._pages.category(category)

    def add_product(self, user: str, product: Product) -> None:
        self._staff.require(user)
        with self._db:
            self._products.add(product)
        self._cache.drop([product.category])

    def change_price(self, user: str, sku: str, pence: int) -> None:
        """Set a price by hand. The product stops following its cost."""
        self._staff.require(user)
        product = self._products.get(sku)
        with self._db:
            self._markups.remove(sku)
            self._prices.set(product, pence, start_revision(self._db, user))

    def follow_cost(self, user: str, sku: str, markup: int) -> bool:
        """Price a product from its cost from now on.

        Returns False if no offer can be priced yet, which leaves the old price until one can.
        """
        self._staff.require(user)
        product = self._products.get(sku)
        with self._db:
            self._markups.set(product.sku, markup)
            unpriced = self._repricer.run([product.sku], start_revision(self._db, user))
        return not unpriced

    def update_rates(self, user: str, sheet: str) -> list[str]:
        """Switch to a new bank sheet and reprice. Returns the products it could not price."""
        self._staff.require(user)
        rates = parse_rates(sheet)
        with self._db:
            self._rates.replace(rates)
            unpriced = self._repricer.run_all(start_revision(self._db, user))
        return sorted(unpriced)

    def change_stock(self, user: str, sku: str, quantity: int) -> None:
        self._staff.require(user)
        product = self._products.get(sku)
        with self._db:
            self._stock.set_level(product, quantity, start_revision(self._db, user))

    def upload_stock_count(self, user: str, file_name: str, content: bytes) -> list[str]:
        """Save a warehouse count, and return what was wrong with the rows left out."""
        self._staff.require(user)
        count = read_stock_count(file_name, content, self._products)
        with self._db:
            save_stock_count(count, self._stock, self._cache, start_revision(self._db, user))
        return count.problems

    def price_history(self, user: str, sku: str) -> list[tuple[str, int]]:
        self._staff.require(user)
        return self._price_log.history(sku)
