from dataclasses import dataclass


@dataclass(frozen=True)
class Discount:
    sku: str
    percent: int


def discount_for(discounts: list[Discount], sku: str) -> int:
    """Best percentage discount offered for `sku`, or 0."""
    return max((discount.percent for discount in discounts if discount.sku == sku), default=0)
