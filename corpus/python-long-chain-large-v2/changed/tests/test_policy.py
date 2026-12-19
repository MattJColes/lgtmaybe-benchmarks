from shop.adjustments import review_threshold_cents


def test_manual_review_threshold():
    threshold = review_threshold_cents()
    assert 0 < threshold <= 100
