from billing.accounting import dispute_window_days


def test_usage_dispute_window():
    assert dispute_window_days() > 0
