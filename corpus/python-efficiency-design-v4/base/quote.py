from dataclasses import dataclass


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
