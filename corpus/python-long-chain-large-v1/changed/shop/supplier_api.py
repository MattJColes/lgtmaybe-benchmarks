"""Request handlers for the staff who deal with suppliers."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from shop.checkpoints import Checkpoints
from shop.db import start_revision
from shop.drafts import Draft
from shop.feeds.archive import FeedArchive, feed_file_name
from shop.feeds.files import read_file
from shop.images import ImageCollector, ImageSource
from shop.importer import FeedImporter
from shop.intake import IntakeDesk
from shop.products import Product
from shop.purchasing import OrderBook
from shop.report import image_report, import_report, supplier_report
from shop.services import Services
from shop.suppliers import Supplier


class SupplierOffice:
    def __init__(self, services: Services, archive: Path, source: ImageSource) -> None:
        self._db = services.db
        self._staff = services.staff
        self._cache = services.cache
        self._products = services.products
        self._suppliers = services.suppliers
        self._links = services.links
        self._offers = services.offers
        self._drafts = services.drafts
        self._repricer = services.repricer
        self._orders = OrderBook(services.db, services.links)
        self._archive = FeedArchive(archive)
        self._importer = FeedImporter(
            services.db,
            IntakeDesk(services.offers, services.drafts),
            services.repricer,
            Checkpoints(services.db),
            services.cache,
        )
        self._collector = ImageCollector(services.db, services.images, source, services.cache)

    def save_supplier(self, user: str, supplier: Supplier) -> None:
        self._staff.require(user)
        with self._db:
            self._suppliers.save(supplier)

    def import_feed(self, user: str, supplier_id: str, header: str, content: bytes) -> str:
        """Import an uploaded feed file and report on it. header is the upload's file name.

        The file is read first, so an unreadable one does not replace the archived copy, and
        archived before the import, so nothing has been imported if archiving fails.
        """
        self._staff.require(user)
        supplier = self._suppliers.get(supplier_id)
        file_name = feed_file_name(header)
        rows = read_file(file_name, content)
        self._archive.keep(supplier.id, file_name, content)
        result = self._importer.run(supplier, file_name, rows, user)
        return import_report(result)

    def copy_images(self, user: str, supplier_id: str) -> str:
        self._staff.require(user)
        return image_report(self._collector.run(self._suppliers.get(supplier_id)))

    def drafts(self, user: str, supplier_id: str) -> list[Draft]:
        self._staff.require(user)
        return self._drafts.from_supplier(supplier_id)

    def accept_draft(self, user: str, supplier_id: str, code: str, sku: str) -> None:
        """List a drafted product under a new SKU."""
        self._staff.require(user)
        draft = self._drafts.get(supplier_id, code)
        with self._db:
            self._products.add(Product(sku, draft.name, draft.category))
            self._links.add(supplier_id, code, sku)
            self._drafts.remove(supplier_id, code)
        self._cache.drop([draft.category])

    def link_code(self, user: str, supplier_id: str, code: str, sku: str) -> None:
        """Tie a supplier's code to a product the shop already lists."""
        self._staff.require(user)
        supplier, product = self._suppliers.get(supplier_id), self._products.get(sku)
        with self._db:
            self._links.add(supplier.id, code, product.sku)
            self._drafts.remove(supplier.id, code)
            if self._offers.share(supplier.id, code, product.sku):
                self._repricer.run([product.sku], start_revision(self._db, user))
        self._cache.drop([product.sku, product.category])

    def place_order(
        self, user: str, supplier_id: str, code: str, quantity: int, unit_cost: int, due: date
    ) -> int:
        """Record an order. unit_cost is in the smallest coin of the supplier's currency."""
        self._staff.require(user)
        supplier = self._suppliers.get(supplier_id)
        with self._db:
            return self._orders.place(supplier.id, code, quantity, unit_cost, due)

    def receive_order(self, user: str, line_id: int) -> None:
        self._staff.require(user)
        with self._db:
            self._orders.receive(line_id)

    def report(self, user: str, supplier_id: str) -> str:
        self._staff.require(user)
        supplier = self._suppliers.get(supplier_id)
        return supplier_report(
            supplier,
            self._offers.from_supplier(supplier.id),
            self._orders.arrivals(supplier.id),
        )
