import pytest

from shop.api import Shop
from shop.staff import NotStaff


def test_a_count_updates_the_product_pages(stocked: Shop) -> None:
    assert "Sold out" in stocked.product_page("CHAIR")
    problems = stocked.upload_stock_count("ana", "count.csv", b"sku,counted\nCHAIR,3\nLAMP,40\n")
    assert problems == []
    assert "Only 3 left" in stocked.product_page("CHAIR")
    assert "In stock" in stocked.product_page("LAMP")


def test_rows_that_cannot_be_used_are_reported(stocked: Shop) -> None:
    content = b"sku,counted\nCHAIR,3\nCHAIR,oops\nLAMP,many\nSOFA,1\n"
    assert stocked.upload_stock_count("ana", "count.csv", content) == [
        "row 1: CHAIR is listed more than once",
        "row 2: CHAIR is listed more than once",
        "row 3: 'many' is not a whole number",
        "row 4: no product 'SOFA'",
    ]
    assert "Sold out" in stocked.product_page("CHAIR")


def test_only_staff_upload_counts(stocked: Shop) -> None:
    with pytest.raises(NotStaff):
        stocked.upload_stock_count("bob", "count.csv", b"sku,counted\nCHAIR,3\n")
