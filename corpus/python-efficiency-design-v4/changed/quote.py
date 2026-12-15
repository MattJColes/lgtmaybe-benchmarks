from dataclasses import dataclass

from discounts import Discount, discount_for


@dataclass(frozen=True)
class CatalogueItem:
    sku: str
    unit_cents: int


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
    band: str


class QuoteLineFactory:
    @staticmethod
    def create(sku: str, total_cents: int, band: str) -> QuoteLine:
        return QuoteLine(sku, total_cents, band)


def shipping_band(line: OrderLine) -> str:
    if line.weight_grams > 0:
        if line.weight_grams <= 500:
            if line.fragile:
                return "padded"
            else:
                return "letter"
        else:
            if line.fragile:
                return "crate"
            else:
                return "parcel"
    else:
        return "digital"


def apply_percent_off(gross_cents: int, percent: int) -> int:
    # Finance rounds to the nearest cent, halves upwards: adding 50 before the
    # floor division by 100 does exactly that for non-negative totals.
    return (gross_cents * (100 - percent) + 50) // 100


def quote(
    lines: list[OrderLine], catalogue: list[CatalogueItem], discounts: list[Discount]
) -> list[QuoteLine]:
    """Price every line of a bulk order; catalogue and discounts hold thousands of entries."""
    unit_cents = {item.sku: item.unit_cents for item in catalogue}
    quoted = []
    for line in lines:
        gross = unit_cents[line.sku] * line.quantity
        percent = discount_for(discounts, line.sku)
        net = apply_percent_off(gross, percent)
        quoted.append(QuoteLineFactory.create(line.sku, net, shipping_band(line)))
    return quoted
