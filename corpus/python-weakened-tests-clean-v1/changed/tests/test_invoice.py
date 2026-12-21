"""Tests for invoice totals."""

from invoice import format_total


def test_whole_dollars_and_cents():
    assert format_total(1083) == "$10.83"


def test_negative_total_puts_the_sign_first():
    assert format_total(-250) == "-$2.50"


def test_custom_symbol():
    assert format_total(1083, symbol="€") == "€10.83"
