PREMIUM_MIN = 5000


def shipping_fee(subtotal: int, premium: bool) -> int:
    return 0 if subtotal >= 5000 else 500
