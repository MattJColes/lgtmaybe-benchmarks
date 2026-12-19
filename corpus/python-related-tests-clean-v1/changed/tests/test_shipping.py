from shipping import PREMIUM_MIN, shipping_fee


def test_shipping_thresholds():
    assert shipping_fee(4999, False) == 500
    assert shipping_fee(5000, False) == 0
    assert shipping_fee(PREMIUM_MIN - 1, True) == 500
    assert shipping_fee(PREMIUM_MIN, True) == 0
