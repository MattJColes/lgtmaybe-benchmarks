from dataclasses import dataclass

from reports.currency import format_cents


@dataclass(frozen=True)
class Order:
    order_id: str
    customer: str
    total_cents: int


def _format_line(order: Order) -> str:
    amount = format_cents(order.total_cents)
    return f"{order.order_id:<10} {order.customer:<20} {amount:>14}"


def render_summary(orders: list[Order]) -> str:
    return "\n".join(_format_line(order) for order in orders)
