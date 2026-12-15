from collections.abc import Sequence

import pytest

from shop.api import Shop
from shop.checkpoints import Checkpoints
from shop.services import Services
from shop.sync import ChannelSync


class FakeChannel:
    def __init__(self) -> None:
        self.prices: list[tuple[str, int]] = []
        self.levels: list[tuple[str, int]] = []
        self.down = False

    def set_prices(self, prices: Sequence[tuple[str, int]]) -> None:
        if self.down:
            raise ConnectionError("marketplace is down")
        self.prices.extend(prices)

    def set_stock(self, levels: Sequence[tuple[str, int]]) -> None:
        self.levels.extend(levels)


@pytest.fixture
def channel() -> FakeChannel:
    return FakeChannel()


@pytest.fixture
def sync(services: Services, channel: FakeChannel) -> ChannelSync:
    return ChannelSync(
        services.db, services.price_log, services.stock, channel, Checkpoints(services.db)
    )


def test_changes_are_sent_once_and_in_order(
    stocked: Shop, sync: ChannelSync, channel: FakeChannel
) -> None:
    stocked.change_price("ana", "CHAIR", 100)
    stocked.change_price("ana", "CHAIR", 200)
    stocked.change_stock("ana", "LAMP", 3)
    assert sync.run() == 3
    assert sync.run() == 0
    stocked.change_price("ana", "LAMP", 300)
    assert sync.run() == 1
    assert channel.prices == [("CHAIR", 100), ("CHAIR", 200), ("LAMP", 300)]
    assert channel.levels == [("LAMP", 3)]


def test_a_long_log_is_sent_in_pages(
    stocked: Shop, sync: ChannelSync, channel: FakeChannel, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("shop.sync.PAGE_SIZE", 2)
    for pence in range(1, 6):
        stocked.change_price("ana", "CHAIR", pence)
    assert sync.run() == 5
    assert [pence for _, pence in channel.prices] == [1, 2, 3, 4, 5]


def test_a_page_the_channel_refused_is_sent_again(
    stocked: Shop, sync: ChannelSync, channel: FakeChannel
) -> None:
    stocked.change_price("ana", "CHAIR", 100)
    channel.down = True
    with pytest.raises(ConnectionError):
        sync.run()
    channel.down = False
    assert sync.run() == 1
    assert channel.prices == [("CHAIR", 100)]
