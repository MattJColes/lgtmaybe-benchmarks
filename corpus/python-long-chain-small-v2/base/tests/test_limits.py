from billing.accounting import payment_days


def test_invoice_due_after_two_weeks():
    assert payment_days() == 14
