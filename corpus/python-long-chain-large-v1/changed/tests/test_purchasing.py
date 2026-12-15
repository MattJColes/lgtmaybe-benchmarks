from datetime import date

import pytest

from shop.purchasing import UnknownOrder
from shop.staff import NotStaff
from shop.supplier_api import SupplierOffice

MAY, JUNE = date(2026, 5, 4), date(2026, 6, 1)


def test_the_report_shows_open_orders(office: SupplierOffice) -> None:
    office.place_order("ana", "nordic", "C-1", 10, 2_000, JUNE)
    first = office.place_order("ana", "nordic", "C-1", 5, 1_000, MAY)
    report = office.report("ana", "nordic")
    assert report == "Nordic Wood: 0 offers\nOn order: €250.00\nCHAIR due 2026-05-04"

    office.receive_order("ana", first)
    assert "On order: €200.00\nCHAIR due 2026-06-01" in office.report("ana", "nordic")


def test_the_report_lists_goods_running_low(office: SupplierOffice) -> None:
    rows = "item,name,category,cost,available\nC-1,Oak chair,,20,2\n"
    office.import_feed("ana", "nordic", "day.csv", rows.encode())
    assert office.report("ana", "nordic") == (
        "Nordic Wood: 1 offers\nRunning low:\nCHAIR (C-1): 2 left"
    )


def test_a_line_is_received_once(office: SupplierOffice) -> None:
    line = office.place_order("ana", "nordic", "C-1", 1, 1, MAY)
    office.receive_order("ana", line)
    with pytest.raises(UnknownOrder):
        office.receive_order("ana", line)


@pytest.mark.parametrize(("code", "quantity", "cost"), [("X", 1, 1), ("C-1", 0, 1), ("C-1", 1, 0)])
def test_orders_are_checked(office: SupplierOffice, code: str, quantity: int, cost: int) -> None:
    with pytest.raises(ValueError):
        office.place_order("ana", "nordic", code, quantity, cost, MAY)


def test_only_staff_see_reports(office: SupplierOffice) -> None:
    with pytest.raises(NotStaff):
        office.report("bob", "nordic")
