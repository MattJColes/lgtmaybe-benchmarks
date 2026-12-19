from pathlib import Path

import pytest

from shop.api import Shop
from shop.db import connect
from shop.images import ImageUnavailable
from shop.products import Product
from shop.services import Services
from shop.staff import Staff
from shop.supplier_api import SupplierOffice
from shop.suppliers import Supplier


class FakeImages:
    """Serves the pictures put in it and refuses every other address."""

    def __init__(self) -> None:
        self.pictures: dict[str, bytes] = {}
        self.requested: list[str] = []

    def get(self, url: str) -> bytes:
        self.requested.append(url)
        if url not in self.pictures:
            raise ImageUnavailable(url)
        return self.pictures[url]


@pytest.fixture
def services(tmp_path: Path) -> Services:
    return Services(connect(), Staff(["ana"]), tmp_path / "pictures")


@pytest.fixture
def images() -> FakeImages:
    return FakeImages()


@pytest.fixture
def stocked(services: Services) -> Shop:
    """A shop that lists a chair and a lamp."""
    shop = Shop(services)
    shop.add_product("ana", Product("CHAIR", "Oak chair", "chairs"))
    shop.add_product("ana", Product("LAMP", "Desk lamp", "lighting"))
    return shop


@pytest.fixture
def office(services: Services, stocked: Shop, images: FakeImages, tmp_path: Path) -> SupplierOffice:
    """Staff handlers with one supplier, whose code C-1 is the chair."""
    office = SupplierOffice(services, tmp_path / "archive", images)
    office.save_supplier(
        "ana",
        Supplier(
            id="nordic",
            name="Nordic Wood",
            currency="EUR",
            columns={"code": "item", "quantity": "available"},
            category_map="Furniture = furniture\nFurniture > Seats = chairs",
            image_url="https://nordic.example/pictures/",
        ),
    )
    office.link_code("ana", "nordic", "C-1", "CHAIR")
    return office
