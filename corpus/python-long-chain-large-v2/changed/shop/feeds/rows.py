"""Checks a supplier's row and turns it into typed values."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

from shop.feeds.files import RawRow
from shop.money import MINOR_DIGITS, to_minor
from shop.suppliers import Supplier

MAX_TEXT = 200


class RowProblem(ValueError):
    """One row cannot be used; the rest of the file still can."""


@dataclass(frozen=True, slots=True)
class FeedRow:
    code: str
    name: str
    category: str
    cost: int
    currency: str
    quantity: int
    image: str


def read_row(raw: RawRow, supplier: Supplier) -> FeedRow:
    def cell(feed_field: str) -> str:
        heading = supplier.heading(feed_field)
        if heading in raw.unreadable:
            raise RowProblem(f"{feed_field} must be text or a number")
        return raw.values.get(heading, "")

    currency = cell("currency").upper() or supplier.currency
    if currency not in MINOR_DIGITS:
        raise RowProblem(f"the shop does not buy in {currency!r}")
    category = cell("category")
    if len(category) > MAX_TEXT:
        raise RowProblem(f"category is longer than {MAX_TEXT} characters")
    return FeedRow(
        code=read_label("code", cell("code")),
        name=read_label("name", cell("name")),
        category=category,
        cost=read_cost(cell("cost"), currency),
        currency=currency,
        quantity=read_quantity(cell("quantity")),
        image=read_image(cell("image")),
    )


def read_label(feed_field: str, text: str) -> str:
    if not text or len(text) > MAX_TEXT or not text.isprintable():
        raise RowProblem(f"{feed_field} must be 1 to {MAX_TEXT} printable characters")
    return text


def read_cost(text: str, currency: str) -> int:
    if not re.fullmatch(r"[0-9]{1,7}(\.[0-9]{1,4})?", text):
        raise RowProblem(f"cost {text!r} is not a plain amount below 10,000,000")
    amount = Decimal(text)
    if not amount:
        raise RowProblem("cost is zero")
    try:
        return to_minor(amount, currency)
    except ValueError as error:
        raise RowProblem(str(error)) from error


def read_quantity(text: str) -> int:
    """The quantity a supplier gives, which some write in words."""
    match text.casefold():
        case "none" | "sold out":
            return 0
        case "unlimited" | "made to order":
            return -1
    if not re.fullmatch(r"[0-9]{1,9}", text):
        raise RowProblem(f"quantity {text!r} is not a whole number")
    return int(text)


def read_image(text: str) -> str:
    """The name of a picture in the supplier's image folder, or "" when there is none."""
    if not text:
        return ""
    if len(text) > MAX_TEXT or not re.fullmatch(
        r"[\w%-][\w.%-]*\.(jpe?g|png)", text, re.ASCII | re.IGNORECASE
    ):
        raise RowProblem(f"image {text!r} is not a plain JPEG or PNG file name")
    return text
