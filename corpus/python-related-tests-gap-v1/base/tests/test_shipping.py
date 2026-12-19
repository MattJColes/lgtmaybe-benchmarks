from shipping import shipping_fee


def test_shipping_thresholds():
    assert shipping_fee(4999, False) == 500
    assert shipping_fee(5000, False) == 0
