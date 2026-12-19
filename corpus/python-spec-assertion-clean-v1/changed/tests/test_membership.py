from membership import renewal_expiry


def test_renewal_extends_expiry_by_thirty_days():
    assert renewal_expiry(100) == 130
