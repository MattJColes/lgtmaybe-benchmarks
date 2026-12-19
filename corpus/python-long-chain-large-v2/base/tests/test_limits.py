from shop.adjustments import floor_cents


def test_catalogue_price_floor():
    assert floor_cents() == 50
