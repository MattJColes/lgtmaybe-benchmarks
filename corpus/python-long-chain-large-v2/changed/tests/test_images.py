from pathlib import Path

from conftest import FakeImages

from shop.api import Shop
from shop.images import JPEG_START
from shop.supplier_api import SupplierOffice

FOLDER = "https://nordic.example/pictures"
PICTURE = JPEG_START + b"oak"
FEED = b"item,name,cost,available,image\nC-1,Oak chair,20,4,oak%20chair.jpg\n"


def test_a_picture_is_copied_once_and_shown(
    stocked: Shop, office: SupplierOffice, images: FakeImages, tmp_path: Path
) -> None:
    images.pictures[f"{FOLDER}/oak%20chair.jpg"] = PICTURE
    office.import_feed("ana", "nordic", "day.csv", FEED)
    assert "<img" not in stocked.product_page("CHAIR")

    assert office.copy_images("ana", "nordic") == "1 pictures copied"
    assert (tmp_path / "pictures" / "nordic" / "oak chair.jpg").read_bytes() == PICTURE
    assert '<img src="/images/nordic/oak%20chair.jpg"' in stocked.product_page("CHAIR")

    assert office.copy_images("ana", "nordic") == "0 pictures copied"
    assert len(images.requested) == 1


def test_a_failed_picture_is_tried_again(office: SupplierOffice, images: FakeImages) -> None:
    office.import_feed("ana", "nordic", "day.csv", FEED)
    failed = "0 pictures copied\n1 pictures failed:\noak%20chair.jpg"
    assert office.copy_images("ana", "nordic") == failed
    images.pictures[f"{FOLDER}/oak%20chair.jpg"] = b"<html>Not found</html>"
    assert office.copy_images("ana", "nordic") == failed
    images.pictures[f"{FOLDER}/oak%20chair.jpg"] = PICTURE
    assert office.copy_images("ana", "nordic") == "1 pictures copied"


def test_a_name_that_cannot_be_shown_fails_alone(
    office: SupplierOffice, images: FakeImages
) -> None:
    rows = b"C-1,Oak chair,20,4,caf%E9.jpg\n"
    office.import_feed("ana", "nordic", "a.csv", b"item,name,cost,available,image\n" + rows)
    images.pictures[f"{FOLDER}/caf%E9.jpg"] = PICTURE
    assert (
        office.copy_images("ana", "nordic") == "0 pictures copied\n1 pictures failed:\ncaf%E9.jpg"
    )
    office.import_feed("ana", "nordic", "b.csv", FEED.replace(b"oak%20", b"oak%00"))
    images.pictures[f"{FOLDER}/oak%00chair.jpg"] = PICTURE
    assert "1 pictures failed:\noak%00chair.jpg" in office.copy_images("ana", "nordic")
