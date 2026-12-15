"""Takes in the file the warehouse exports after counting its shelves."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from shop.feeds.files import read_file
from shop.page_cache import PageCache
from shop.products import ProductStore
from shop.stock import StockRoom


@dataclass(frozen=True, slots=True)
class StockCount:
    levels: dict[str, int]
    problems: list[str]


def read_stock_count(file_name: str, content: bytes, products: ProductStore) -> StockCount:
    """Read the columns sku and counted.

    A SKU listed twice is left out altogether, because either count could be the right one.
    """
    raws = read_file(file_name, content)
    listed = Counter(raw.values.get("sku", "") for raw in raws)
    known = products.known(listed)
    levels, problems = {}, []
    for raw in raws:
        sku, counted = raw.values.get("sku", ""), raw.values.get("counted", "")
        if sku not in known:
            problems.append(f"row {raw.number}: no product {sku!r}")
        elif listed[sku] > 1:
            problems.append(f"row {raw.number}: {sku} is listed more than once")
        elif not re.fullmatch(r"[0-9]{1,9}", counted):
            problems.append(f"row {raw.number}: {counted!r} is not a whole number")
        else:
            levels[sku] = int(counted)
    return StockCount(levels, problems)


def save_stock_count(count: StockCount, stock: StockRoom, cache: PageCache, revision: int) -> None:
    stock.save(count.levels, revision)
    cache.drop(count.levels)
