from clinic.advance import booking_horizon


def test_returning_patient_can_book_a_quarter_ahead():
    assert booking_horizon(3) == 90
