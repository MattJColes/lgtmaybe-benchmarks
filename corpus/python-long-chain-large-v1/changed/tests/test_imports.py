from pathlib import Path

import pytest

from shop.api import Shop
from shop.drafts import Draft, UnknownDraft
from shop.feeds.files import FeedError
from shop.services import Services
from shop.staff import NotStaff
from shop.supplier_api import SupplierOffice

HEADINGS = "item,name,category,cost,available,image\n"
CHAIR = "C-1,Oak chair,Furniture > Seats,20.00,4,\n"
STOOL = "S-1,Oak stool,Furniture > Seats > Stools,9.00,7,\n"
RATES = "currency,units,pounds\nEUR,1,0.85\nSEK,100,7.50\n"


def feed(*rows: str) -> bytes:
    return (HEADINGS + "".join(rows)).encode()


def test_an_import_updates_stock_and_price(stocked: Shop, office: SupplierOffice) -> None:
    stocked.update_rates("ana", RATES)
    stocked.change_stock("ana", "CHAIR", 1)
    assert stocked.follow_cost("ana", "CHAIR", 50) is False
    assert "Price on request" in stocked.product_page("CHAIR")
    stocked.category_page("chairs")

    report = office.import_feed("ana", "nordic", "day.csv", feed(CHAIR))

    assert report == "day.csv: 1 rows read, 0 read before\n1 products updated"
    for page in (stocked.product_page("CHAIR"), stocked.category_page("chairs")):
        assert "£25.50" in page
        assert "Only 5 left" in page


def test_a_json_feed_is_imported(stocked: Shop, office: SupplierOffice) -> None:
    content = b'[{"item": "C-1", "name": "Oak chair", "cost": 20.5, "available": 12}]'
    office.import_feed("ana", "nordic", "day.json", content)
    assert "In stock" in stocked.product_page("CHAIR")


def test_a_file_sent_again_is_read_from_its_new_rows(stocked: Shop, office: SupplierOffice) -> None:
    office.import_feed("ana", "nordic", "day.csv", feed(CHAIR))
    later = CHAIR.replace(",4,", ",2,")
    report = office.import_feed("ana", "nordic", "day.csv", feed(CHAIR, later))
    assert "1 rows read, 1 read before" in report
    assert "Only 2 left" in stocked.product_page("CHAIR")


def test_bad_rows_are_reported_and_the_rest_imported(office: SupplierOffice) -> None:
    bad = CHAIR.replace("20.00", "free")
    report = office.import_feed("ana", "nordic", "day.csv", feed(bad, CHAIR))
    assert "1 products updated" in report
    assert "row 1: cost 'free' is not a plain amount" in report


def test_a_long_list_of_problems_is_cut_short(office: SupplierOffice) -> None:
    report = office.import_feed("ana", "nordic", "day.csv", feed(*["C-1,,,1,1,\n"] * 25))
    assert "25 rows could not be used" in report
    assert "row 20:" in report
    assert "row 21:" not in report
    assert "and 5 more" in report


def test_an_unlinked_code_becomes_a_draft(office: SupplierOffice) -> None:
    report = office.import_feed("ana", "nordic", "day.csv", feed(STOOL))
    assert "1 codes are not linked to a product: S-1" in report
    assert office.drafts("ana", "nordic") == [Draft("nordic", "S-1", "Oak stool", "chairs")]


def test_an_accepted_draft_is_listed_and_updated_by_later_files(
    stocked: Shop, office: SupplierOffice
) -> None:
    office.import_feed("ana", "nordic", "monday.csv", feed(STOOL))
    stocked.category_page("chairs")
    office.accept_draft("ana", "nordic", "S-1", "STOOL")
    assert "Oak stool" in stocked.category_page("chairs")
    assert office.drafts("ana", "nordic") == []
    office.import_feed("ana", "nordic", "tuesday.csv", feed(STOOL))
    assert "In stock" in stocked.product_page("STOOL")


def test_a_draft_stays_when_its_sku_is_taken(office: SupplierOffice) -> None:
    office.import_feed("ana", "nordic", "day.csv", feed(STOOL))
    with pytest.raises(ValueError, match="already in use"):
        office.accept_draft("ana", "nordic", "S-1", "CHAIR")
    assert len(office.drafts("ana", "nordic")) == 1
    with pytest.raises(UnknownDraft):
        office.accept_draft("ana", "nordic", "S-2", "STOOL")


def test_one_code_can_supply_two_products(stocked: Shop, office: SupplierOffice) -> None:
    office.link_code("ana", "nordic", "C-1", "LAMP")
    report = office.import_feed("ana", "nordic", "day.csv", feed(CHAIR))
    assert "2 products updated" in report
    assert "Only 4 left" in stocked.product_page("LAMP")


def test_a_product_linked_to_a_code_in_use_shares_its_terms(
    stocked: Shop, office: SupplierOffice
) -> None:
    stocked.update_rates("ana", RATES)
    stocked.follow_cost("ana", "LAMP", 50)
    office.import_feed("ana", "nordic", "day.csv", feed(CHAIR))
    assert "Sold out" in stocked.category_page("lighting")
    office.link_code("ana", "nordic", "C-1", "LAMP")
    page = stocked.category_page("lighting")
    assert "£25.50" in page
    assert "Only 4 left" in page


def test_a_product_priced_by_a_later_batch_is_not_reported(
    stocked: Shop, office: SupplierOffice, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("shop.importer.BATCH_SIZE", 1)
    stocked.update_rates("ana", RATES)
    stocked.follow_cost("ana", "CHAIR", 0)
    rows = "item,cost,currency,name,available\nC-1,5,USD,Chair,1\nC-1,5,EUR,Chair,1\n"
    first, _, _ = rows.rpartition("C-1")
    assert "No exchange rate" in office.import_feed("ana", "nordic", "a.csv", first.encode())
    assert "No exchange rate" not in office.import_feed("ana", "nordic", "b.csv", rows.encode())


def test_an_interrupted_import_carries_on_from_its_batch(
    services: Services, office: SupplierOffice, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("shop.importer.BATCH_SIZE", 1)
    save, calls = services.offers.save, []

    def fail_second(supplier_id: str, rows: list[object]) -> object:
        calls.append(rows)
        if len(calls) == 2:
            raise RuntimeError("power cut")
        return save(supplier_id, rows)

    monkeypatch.setattr(type(services.offers), "save", lambda _, *args: fail_second(*args))
    with pytest.raises(RuntimeError):
        office.import_feed("ana", "nordic", "day.csv", feed(CHAIR, CHAIR))
    report = office.import_feed("ana", "nordic", "day.csv", feed(CHAIR, CHAIR))
    assert "1 rows read, 1 read before" in report


def test_the_file_is_archived(office: SupplierOffice, tmp_path: Path) -> None:
    office.import_feed("ana", "nordic", "may%20day.csv", feed(CHAIR))
    archived = tmp_path / "archive" / "nordic"
    assert [path.name for path in archived.iterdir()] == ["may day.csv"]
    assert (archived / "may day.csv").read_bytes() == feed(CHAIR)


def test_nothing_is_imported_when_the_archive_fails(
    stocked: Shop, office: SupplierOffice, tmp_path: Path
) -> None:
    (tmp_path / "archive").write_text("in the way")
    with pytest.raises(OSError):
        office.import_feed("ana", "nordic", "day.csv", feed(CHAIR))
    assert "Sold out" in stocked.product_page("CHAIR")


def test_an_unreadable_file_leaves_the_archived_copy(
    office: SupplierOffice, tmp_path: Path
) -> None:
    office.import_feed("ana", "nordic", "day.csv", feed(CHAIR))
    with pytest.raises(FeedError):
        office.import_feed("ana", "nordic", "day.csv", b"\xff")
    assert (tmp_path / "archive" / "nordic" / "day.csv").read_bytes() == feed(CHAIR)


def test_imports_need_staff_and_a_plain_file_name(office: SupplierOffice) -> None:
    with pytest.raises(NotStaff):
        office.import_feed("bob", "nordic", "day.csv", feed(CHAIR))
    with pytest.raises(FeedError):
        office.import_feed("ana", "nordic", "../day.csv", feed(CHAIR))
