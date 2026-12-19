from clinic.advance import cancellation_notice_hours


def test_recurring_notice():
    ordinary = cancellation_notice_hours(recurring=False)
    assert ordinary == 24
    assert cancellation_notice_hours(recurring=True) > ordinary
