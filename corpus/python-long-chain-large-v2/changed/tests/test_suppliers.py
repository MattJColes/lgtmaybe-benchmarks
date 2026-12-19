from dataclasses import replace

import pytest

from shop.categories import CategoryMap
from shop.db import connect
from shop.suppliers import Supplier, SupplierStore, UnknownSupplier

NORDIC = Supplier(
    "nordic", "Nordic Wood", "EUR", {"code": "item"}, "Seats = chairs", "https://nordic.example"
)


def test_a_supplier_is_stored_whole_and_can_be_updated() -> None:
    store = SupplierStore(connect())
    store.save(NORDIC)
    assert store.get("nordic") == NORDIC
    renamed = replace(NORDIC, name="Nordic", columns={})
    store.save(renamed)
    assert store.get("nordic") == renamed


def test_a_currency_is_fixed_once_saved() -> None:
    store = SupplierStore(connect())
    store.save(NORDIC)
    with pytest.raises(ValueError, match="cannot change"):
        store.save(replace(NORDIC, currency="SEK"))
    assert store.get("nordic").currency == "EUR"


def test_an_unknown_supplier() -> None:
    with pytest.raises(UnknownSupplier):
        SupplierStore(connect()).get("nobody")


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "../nordic"},
        {"currency": "XYZ"},
        {"columns": {"colour": "farbe"}},
        {"image_url": "http://nordic.example"},
        {"category_map": "Seats"},
    ],
)
def test_settings_are_checked(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        SupplierStore(connect()).save(replace(NORDIC, **changes))


def test_a_category_falls_back_to_its_nearest_parent() -> None:
    ours = CategoryMap("# furniture\nHome = home\n\nHome > Seats = chairs")
    assert ours.find("home > SEATS > Stools") == "chairs"
    assert ours.find("Home > Rugs") == "home"
    assert ours.find("Garden") is None
    assert ours.find("") is None


def test_a_supplier_translates_its_own_categories() -> None:
    assert NORDIC.category_for("Seats > Stools") == "chairs"
    assert NORDIC.category_for("Tables") is None


def test_a_category_may_contain_an_equals_sign() -> None:
    assert CategoryMap("A = B > C = ours").find("A = B > C") == "ours"
