from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from discounts import Discount, discount_for


@dataclass(frozen=True)
class OrderLine:
    sku: str
    quantity: int
    weight_grams: int
    fragile: bool


@dataclass(frozen=True)
class QuoteLine:
    sku: str
    total_cents: int
    shipping_cents: int
    band: str


def shipping_cents(line: OrderLine) -> int:
    if line.weight_grams <= 0:
        return 0
    if line.weight_grams <= 500:
        return 600 if line.fragile else 350
    if line.weight_grams <= 2000:
        return 1200 if line.fragile else 800
    return 2500


def shipping_band(line: OrderLine) -> str:
    if line.weight_grams <= 0:
        return "digital"
    if line.weight_grams < 500:
        return "padded" if line.fragile else "letter"
    if line.weight_grams <= 2000:
        return "fragile-parcel" if line.fragile else "parcel"
    return "freight"


def apply_percent_off(gross_cents: int, percent: int) -> int:
    # Finance rounds to the nearest cent, halves upwards: adding 50 before the
    # floor division by 100 does exactly that for non-negative totals.
    return (gross_cents * (100 - percent) + 50) // 100


ROUNDING_STRATEGIES: dict[str, Callable[[int, int], int]] = {"half_up": apply_percent_off}


def quote(
    lines: list[OrderLine],
    unit_cents: dict[str, int],
    discounts: list[Discount],
    today: date,
    rounding: str = "half_up",
) -> list[QuoteLine]:
    """Price a bulk order; it can hold thousands of lines and of active discounts."""
    round_net = ROUNDING_STRATEGIES[rounding]
    quoted = []
    for line in lines:
        if line.sku not in unit_cents:
            raise ValueError(f"unknown sku: {line.sku}")
        gross = unit_cents[line.sku] * line.quantity
        net = round_net(gross, discount_for(discounts, line.sku, today))
        quoted.append(QuoteLine(line.sku, net, shipping_cents(line), shipping_band(line)))
    return quoted
