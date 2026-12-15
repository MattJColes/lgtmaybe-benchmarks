from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Discount:
    sku: str
    percent: int
    starts: date
    ends: date

    def __post_init__(self) -> None:
        if not 0 <= self.percent <= 100:
            raise ValueError(f"percent must be between 0 and 100, got {self.percent}")


def discount_for(discounts: list[Discount], sku: str, today: date) -> int:
    """Best percentage discount for `sku` active on `today` (`ends` is exclusive), or 0."""
    return max(
        (
            discount.percent
            for discount in discounts
            if discount.sku == sku and discount.starts <= today < discount.ends
        ),
        default=0,
    )
