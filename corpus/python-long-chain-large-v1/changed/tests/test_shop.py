import pytest

from shop.api import Shop
from shop.pages import UnknownCategory
from shop.products import Product, UnknownProduct
from shop.services import Services
from shop.staff import NotStaff


@pytest.fixture
def shop(services: Services) -> Shop:
    shop = Shop(services)
    shop.add_product("ana", Product("CHAIR", "Oak <chair>", "chairs", "Solid oak"))
    return shop


def test_a_product_without_price_or_stock(shop: Shop) -> None:
    page = shop.product_page("CHAIR")
    assert "Oak &lt;chair&gt;" in page
    assert "Price on request" in page
    assert "Sold out" in page


def test_pages_follow_price_and_stock_changes(shop: Shop) -> None:
    shop.product_page("CHAIR")
    shop.category_page("chairs")
    shop.change_price("ana", "CHAIR", 123_450)
    shop.change_stock("ana", "CHAIR", 3)
    for page in (shop.product_page("CHAIR"), shop.category_page("chairs")):
        assert "£1,234.50" in page
        assert "Only 3 left" in page


def test_a_new_product_joins_its_category_page(shop: Shop) -> None:
    shop.category_page("chairs")
    shop.add_product("ana", Product("STOOL", "Stool", "chairs"))
    assert "Stool" in shop.category_page("chairs")


def test_price_history_names_the_author(shop: Shop) -> None:
    shop.change_price("ana", "CHAIR", 100)
    shop.change_price("ana", "CHAIR", 200)
    assert shop.price_history("ana", "CHAIR") == [("ana", 100), ("ana", 200)]


def test_unknown_pages(shop: Shop) -> None:
    with pytest.raises(UnknownProduct):
        shop.product_page("NOPE")
    with pytest.raises(UnknownCategory):
        shop.category_page("nope")


def test_a_sku_is_used_once(shop: Shop) -> None:
    with pytest.raises(ValueError, match="already in use"):
        shop.add_product("ana", Product("CHAIR", "Another", "chairs"))


def test_rejected_changes_leave_no_trace(shop: Shop) -> None:
    with pytest.raises(ValueError, match="above zero"):
        shop.change_price("ana", "CHAIR", 0)
    with pytest.raises(ValueError, match="negative"):
        shop.change_stock("ana", "CHAIR", -1)
    assert shop.price_history("ana", "CHAIR") == []


@pytest.mark.parametrize("change", ["change_price", "change_stock"])
def test_only_staff_make_changes(shop: Shop, change: str) -> None:
    with pytest.raises(NotStaff):
        getattr(shop, change)("bob", "CHAIR", 5)
