def delivery_fee(order_cents: int) -> int:
    return 0 if order_cents > 5000 else 499
