import json

import pytest

from shop.feeds.archive import feed_file_name
from shop.feeds.files import FeedError, RawRow, read_file
from shop.feeds.rows import FeedRow, RowProblem, read_row
from shop.suppliers import Supplier

NORDIC = Supplier("nordic", "Nordic Wood", "EUR", columns={"code": "item"})
GOOD = {
    "item": "C-1",
    "name": "Oak chair",
    "category": "Furniture > Seats",
    "cost": "12.50",
    "quantity": "8",
    "image": "oak%20chair.jpg",
}


def read(**changes: str) -> FeedRow:
    return read_row(RawRow(1, GOOD | changes), NORDIC)


def test_a_csv_file_is_read_by_heading() -> None:
    rows = read_file("day.csv", "﻿item, cost\r\nC-1, 2.50 \r\n\r\nC-2\r\n".encode())
    assert rows == [
        RawRow(1, {"item": "C-1", "cost": "2.50"}),
        RawRow(2, {"item": "C-2", "cost": ""}),
    ]


def test_cells_past_the_last_heading_are_ignored() -> None:
    assert read_file("day.csv", b"item\nC-1,extra,more\n") == [RawRow(1, {"item": "C-1"})]


def test_json_numbers_keep_the_digits_they_were_written_with() -> None:
    rows = read_file("day.JSON", b'[{"item": " C-1 ", "cost": 12.10, "image": null}]')
    assert rows == [RawRow(1, {"item": "C-1", "cost": "12.10"})]


@pytest.mark.parametrize("heading", ["item", "name", "category", "cost"])
@pytest.mark.parametrize("value", [["C-1"], {"a": 1}, True])
def test_a_json_value_must_be_text_or_a_number(heading: str, value: object) -> None:
    rows = read_file("day.json", json.dumps([GOOD | {heading: value, "size": [1, 2]}]).encode())
    with pytest.raises(RowProblem, match="must be text or a number"):
        read_row(rows[0], NORDIC)


def test_a_nested_json_value_the_shop_does_not_use_is_ignored() -> None:
    rows = read_file("day.json", json.dumps([GOOD | {"size": [1, 2]}]).encode())
    assert read_row(rows[0], NORDIC) == read()


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("day.json", b"{"),
        ("day.json", b'{"item": "C-1"}'),
        ("day.json", b"[1]"),
        ("day.csv", b"\xff\xfe"),
        ("day.csv", b"item\n" + b"x" * 200_000),
    ],
)
def test_unreadable_files_are_refused_whole(name: str, content: bytes) -> None:
    with pytest.raises(FeedError):
        read_file(name, content)


def test_a_file_has_a_size_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("shop.feeds.files.MAX_BYTES", 4)
    with pytest.raises(FeedError, match="larger"):
        read_file("day.csv", b"item\n")


def test_a_row_becomes_typed_values() -> None:
    assert read() == FeedRow(
        code="C-1",
        name="Oak chair",
        category="Furniture > Seats",
        cost=1_250,
        currency="EUR",
        quantity=8,
        image="oak%20chair.jpg",
    )


def test_a_row_can_name_its_own_currency() -> None:
    row = read(currency="jpy", cost="1800")
    assert (row.cost, row.currency) == (1_800, "JPY")


@pytest.mark.parametrize(
    ("words", "quantity"), [("None", 0), ("sold out", 0), ("unlimited", -1), ("Made to order", -1)]
)
def test_a_quantity_can_be_written_in_words(words: str, quantity: int) -> None:
    assert read(quantity=words).quantity == quantity


def test_picture_and_upload_names_may_be_in_capitals() -> None:
    assert read(image="CHAIR.JPG").image == "CHAIR.JPG"
    assert feed_file_name("DAY.CSV") == "DAY.CSV"


def test_a_row_without_a_picture() -> None:
    assert read(image="").image == ""


@pytest.mark.parametrize(
    "changes",
    [
        {"item": ""},
        {"item": "C\n1"},
        {"name": "x" * 201},
        {"category": "x" * 201},
        {"currency": "XYZ"},
        {"cost": ""},
        {"cost": "0.00"},
        {"cost": "-1"},
        {"cost": "NaN"},
        {"cost": "1e5"},
        {"cost": "1.005"},
        {"cost": "18.50", "currency": "JPY"},
        {"quantity": ""},
        {"quantity": "-1"},
        {"quantity": "2.5"},
        {"image": "../chair.jpg"},
        {"image": ".hidden.jpg"},
        {"image": "chair.svg"},
    ],
)
def test_bad_rows_are_refused(changes: dict[str, str]) -> None:
    with pytest.raises(RowProblem):
        read(**changes)


def test_upload_names_are_decoded() -> None:
    assert feed_file_name("may%20prices.csv") == "may prices.csv"


@pytest.mark.parametrize(
    "header", ["../day.csv", "%2E%2E%2Fday.csv", "a%2Fday.csv", ".csv", "day.txt", "day.csv%0A"]
)
def test_upload_names_stay_inside_the_archive(header: str) -> None:
    with pytest.raises(FeedError):
        feed_file_name(header)
