PREMIUM_MIN = 2500


def shipping_fee(subtotal: int, premium: bool) -> int:
    if premium and subtotal >= PREMIUM_MIN:
        return 0
    return 0 if subtotal >= 5000 else 500
