"""Sends price and stock changes to the marketplace the shop also sells on.

Only units on the shop's own shelves are offered there. The shop's pages add what suppliers
can send, but marketplace orders must leave the same day, which supplier stock cannot.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Sequence
from typing import Protocol

from shop.changes import Change
from shop.checkpoints import Checkpoints
from shop.price_log import PriceLog
from shop.stock import StockRoom

PAGE_SIZE = 200


class Channel(Protocol):
    """The marketplace. Both calls set absolute values in order, so repeating one is safe."""

    def set_prices(self, prices: Sequence[tuple[str, int]]) -> None: ...

    def set_stock(self, levels: Sequence[tuple[str, int]]) -> None: ...


class ChannelSync:
    def __init__(
        self,
        db: sqlite3.Connection,
        prices: PriceLog,
        stock: StockRoom,
        channel: Channel,
        checkpoints: Checkpoints,
    ) -> None:
        self._db = db
        self._prices = prices
        self._stock = stock
        self._channel = channel
        self._checkpoints = checkpoints

    def run(self) -> int:
        """Send everything new and return how many changes that was.

        The scheduler calls this every few minutes.
        """
        return self._follow(
            "channel/prices", self._prices.after, self._channel.set_prices
        ) + self._follow("channel/stock", self._stock.changes_after, self._channel.set_stock)

    def _follow(
        self,
        job: str,
        read: Callable[[int, int], list[Change]],
        send: Callable[[Sequence[tuple[str, int]]], None],
    ) -> int:
        """Send a log page by page, saving the position once the channel has each page."""
        sent = 0
        while changes := read(self._checkpoints.get(job), PAGE_SIZE):
            send([(change.sku, change.value) for change in changes])
            with self._db:
                self._checkpoints.save(job, changes[-1].position)
            sent += len(changes)
        return sent
