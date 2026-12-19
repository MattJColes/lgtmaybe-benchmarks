from decimal import Decimal

import pytest

from shop.api import Shop
from shop.feeds.rows import FeedRow
from shop.money import format_amount, to_minor
from shop.pricing import selling_price
from shop.rates import parse_rates
from shop.services import Services
from shop.supplier_api import SupplierOffice
from shop.suppliers import Supplier

SHEET = "currency,units,pounds\nEUR,1,0.80\nSEK,100,7.50\nCHF,1,0.88\n"


def offer(services: Services, supplier_id: str, code: str, cost: int, currency: str) -> None:
    row = FeedRow(code, "Oak chair", "", cost, currency, 1, "")
    with services.db:
        services.offers.save(supplier_id, [row])


@pytest.mark.parametrize(
    ("coins", "currency", "text"),
    [
        (5, "GBP", "£0.05"),
        (123_450, "EUR", "€1,234.50"),
        (1_800, "JPY", "JPY 1,800"),
        (1_250, "SEK", "SEK 12.50"),
    ],
)
def test_amounts_are_written_with_their_currencys_decimals(
    coins: int, currency: str, text: str
) -> None:
    assert format_amount(coins, currency) == text


def test_written_amounts_become_coins() -> None:
    assert to_minor(Decimal("12.5"), "EUR") == 1_250
    assert to_minor(Decimal("1800"), "JPY") == 1_800
    with pytest.raises(ValueError, match="too many decimals"):
        to_minor(Decimal("0.5"), "JPY")


def test_rates_are_read_for_the_currencies_the_shop_uses() -> None:
    assert parse_rates(SHEET) == {"EUR": Decimal("0.80"), "SEK": Decimal("0.075")}


@pytest.mark.parametrize("ending", ["\r\n", "\r"])
def test_a_sheet_may_use_any_line_ending(ending: str) -> None:
    assert parse_rates(SHEET.replace("\n", ending)) == parse_rates(SHEET)


@pytest.mark.parametrize(
    "sheet",
    [
        "",
        "currency,units,pounds\nCHF,1,0.88\n",
        "currency,units,pounds\nEUR,0,0.80\n",
        "currency,units,pounds\nEUR,1\n",
        "currency,units,pounds\nEUR,1," + "9" * 200_000,
        "currency,units,pounds\nEUR,1,-0.80\n",
    ],
)
def test_a_damaged_sheet_is_refused(sheet: str) -> None:
    with pytest.raises(ValueError):
        parse_rates(sheet)


def test_a_markup_rounds_up_to_a_whole_penny() -> None:
    assert selling_price(Decimal("100"), 50) == 150
    assert selling_price(Decimal("100.1"), 0) == 101


def test_the_cheapest_offer_sets_the_price(
    services: Services, stocked: Shop, office: SupplierOffice
) -> None:
    office.save_supplier("ana", Supplier("svea", "Svea", "SEK"))
    office.link_code("ana", "svea", "900", "CHAIR")
    stocked.update_rates("ana", SHEET)
    offer(services, "nordic", "C-1", 2_000, "EUR")
    offer(services, "svea", "900", 16_000, "SEK")
    assert stocked.follow_cost("ana", "CHAIR", 100)
    assert "£24.00" in stocked.product_page("CHAIR")


def test_new_rates_reprice_products_that_follow_their_cost(
    services: Services, stocked: Shop, office: SupplierOffice
) -> None:
    stocked.update_rates("ana", SHEET)
    offer(services, "nordic", "C-1", 2_000, "EUR")
    stocked.follow_cost("ana", "CHAIR", 0)
    stocked.category_page("chairs")
    assert stocked.update_rates("ana", SHEET.replace("0.80", "0.90")) == []
    assert "£18.00" in stocked.category_page("chairs")
    stocked.update_rates("ana", SHEET.replace("0.80", "0.90"))
    assert stocked.price_history("ana", "CHAIR") == [("ana", 1_600), ("ana", 1_800)]


def test_a_currency_missing_from_the_sheet_leaves_the_price(
    services: Services, stocked: Shop, office: SupplierOffice
) -> None:
    stocked.update_rates("ana", SHEET)
    offer(services, "nordic", "C-1", 2_000, "EUR")
    stocked.follow_cost("ana", "CHAIR", 0)
    without_euro = "currency,units,pounds\nSEK,100,7.50\n"
    assert stocked.update_rates("ana", without_euro) == ["CHAIR"]
    assert "£16.00" in stocked.product_page("CHAIR")


def test_a_price_set_by_hand_stops_following_the_cost(
    services: Services, stocked: Shop, office: SupplierOffice
) -> None:
    stocked.update_rates("ana", SHEET)
    offer(services, "nordic", "C-1", 2_000, "EUR")
    stocked.follow_cost("ana", "CHAIR", 0)
    stocked.change_price("ana", "CHAIR", 5_000)
    stocked.update_rates("ana", SHEET.replace("0.80", "0.90"))
    assert "£50.00" in stocked.product_page("CHAIR")


@pytest.mark.parametrize("markup", [-1, 1_001])
def test_a_markup_has_limits(stocked: Shop, markup: int) -> None:
    with pytest.raises(ValueError, match="markup"):
        stocked.follow_cost("ana", "CHAIR", markup)
