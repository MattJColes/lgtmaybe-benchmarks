"""Keeps the latest copy of each file a supplier sent."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote

from shop.feeds.files import FeedError
from shop.storage import write_whole


def feed_file_name(header: str) -> str:
    """Read the file name from an upload's header, which percent-encodes it."""
    name = unquote(header)
    if len(name) > 100 or not re.fullmatch(
        r"\w[\w .-]*\.(csv|json)", name, re.ASCII | re.IGNORECASE
    ):
        raise FeedError(f"{header!r} is not a plain CSV or JSON file name")
    return name


class FeedArchive:
    def __init__(self, root: Path) -> None:
        self._root = root

    def keep(self, supplier_id: str, file_name: str, content: bytes) -> None:
        """Store a file, replacing any copy already kept under its name."""
        write_whole(self._root / supplier_id / file_name, content)
