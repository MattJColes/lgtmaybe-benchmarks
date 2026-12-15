"""Builds the stores once, so every handler shares the same database and page cache."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from shop.drafts import DraftStore
from shop.images import ImageStore
from shop.links import LinkStore
from shop.offers import OfferStore
from shop.page_cache import PageCache
from shop.price_log import PriceLog
from shop.prices import PriceList
from shop.pricing import MarkupStore, Repricer
from shop.products import ProductStore
from shop.rates import RateStore
from shop.staff import Staff
from shop.stock import StockRoom
from shop.suppliers import SupplierStore


class Services:
    def __init__(self, db: sqlite3.Connection, staff: Staff, pictures: Path) -> None:
        self.db = db
        self.staff = staff
        self.cache = PageCache()
        self.products = ProductStore(db)
        self.price_log = PriceLog(db)
        self.prices = PriceList(db, self.price_log, self.cache)
        self.stock = StockRoom(db, self.cache)
        self.suppliers = SupplierStore(db)
        self.links = LinkStore(db)
        self.offers = OfferStore(db)
        self.images = ImageStore(db, pictures)
        self.drafts = DraftStore(db)
        self.rates = RateStore(db)
        self.markups = MarkupStore(db)
        self.repricer = Repricer(self.offers, self.rates, self.markups, self.prices)
