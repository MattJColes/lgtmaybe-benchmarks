"""Amounts of money in the currencies the shop deals in."""

from __future__ import annotations

from decimal import Decimal

SHOP_CURRENCY = "GBP"

# Digits after the decimal point in each currency the shop buys in.
MINOR_DIGITS = {"GBP": 2, "EUR": 2, "USD": 2, "SEK": 2, "JPY": 0}
SYMBOLS = {"GBP": "£", "EUR": "€", "USD": "$"}


def to_minor(amount: Decimal, currency: str) -> int:
    """Turn a written amount such as 12.50 into a whole number of coins."""
    coins = amount.scaleb(MINOR_DIGITS[currency])
    if coins != coins.to_integral_value():
        raise ValueError(f"{amount} has too many decimals for {currency}")
    return int(coins)


def format_amount(coins: int, currency: str = SHOP_CURRENCY) -> str:
    """Format minor units for display, with the currency code where it has no symbol."""
    digits = MINOR_DIGITS[currency]
    symbol = SYMBOLS.get(currency, f"{currency} ")
    return f"{symbol}{Decimal(coins).scaleb(-digits):,.{digits}f}"
