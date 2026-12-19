"""Copies product pictures from suppliers."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from shop.image_names import Picture, UnusableName
from shop.page_cache import PageCache
from shop.storage import write_whole
from shop.suppliers import Supplier

JPEG_START, PNG_START = b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n"


class ImageUnavailable(Exception):
    """The supplier's server did not return the picture."""


class ImageSource(Protocol):
    def get(self, url: str) -> bytes:
        """Download a picture within the client's time and size limits.

        Raises ImageUnavailable for any failure, including a redirect to another host.
        """


class ImageStore:
    """Pictures on disk, in a folder for each supplier, and the offers that show them."""

    def __init__(self, db: sqlite3.Connection, root: Path) -> None:
        self._db = db
        self._root = root

    def missing(self, supplier_id: str) -> list[Picture]:
        """Pictures the supplier's offers name that have not been copied yet."""
        rows = self._db.execute(
            "SELECT DISTINCT image FROM offers WHERE supplier_id = ? AND image <> ''"
            " AND image NOT IN (SELECT name FROM images WHERE supplier_id = ?) ORDER BY image",
            (supplier_id, supplier_id),
        )
        return [Picture(row["image"]) for row in rows]

    def keep(self, supplier_id: str, picture: Picture, content: bytes) -> None:
        write_whole(self._root / supplier_id / picture.file, content)

    def record(self, supplier_id: str, picture: Picture) -> list[str]:
        """Note that a picture was copied, and return the products it belongs to."""
        self._db.execute(
            "INSERT INTO images (supplier_id, name, file) VALUES (?, ?, ?)",
            (supplier_id, picture.name, picture.file),
        )
        rows = self._db.execute(
            "SELECT DISTINCT sku FROM offers WHERE supplier_id = ? AND image = ?",
            (supplier_id, picture.name),
        )
        return [row["sku"] for row in rows]

    def for_product(self, sku: str) -> str | None:
        """The path of one picture of the product, below the pictures folder."""
        row = self._db.execute(
            "SELECT supplier_id, file FROM offers"
            " JOIN images USING (supplier_id) WHERE sku = ? AND images.name = offers.image"
            " ORDER BY supplier_id, offers.code LIMIT 1",
            (sku,),
        ).fetchone()
        return None if row is None else f"{row['supplier_id']}/{row['file']}"


@dataclass(frozen=True, slots=True)
class Copied:
    images: int
    failed: Sequence[str]


class ImageCollector:
    """Copies each picture once: suppliers give a changed picture a new name."""

    def __init__(
        self, db: sqlite3.Connection, store: ImageStore, source: ImageSource, cache: PageCache
    ) -> None:
        self._db = db
        self._store = store
        self._source = source
        self._cache = cache

    def run(self, supplier: Supplier) -> Copied:
        """Copy the supplier's missing pictures. Failed ones are tried again next time."""
        if not supplier.image_url:
            return Copied(0, [])
        missing, failed = self._store.missing(supplier.id), []
        for picture in missing:
            try:
                content = self._source.get(f"{supplier.image_url.rstrip('/')}/{picture.name}")
                if not content.startswith((JPEG_START, PNG_START)):
                    raise ImageUnavailable(picture.name)
                self._store.keep(supplier.id, picture, content)
            except (ImageUnavailable, UnusableName):
                failed.append(picture.name)
                continue
            with self._db:
                skus = self._store.record(supplier.id, picture)
            self._cache.drop(skus)
        return Copied(len(missing) - len(failed), failed)
