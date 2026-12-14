from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    customer: str
    total_cents: int


def render_summary(orders: list[Order]) -> str:
    lines = [f"{order.order_id} {order.customer} {order.total_cents}" for order in orders]
    return "\n".join(lines)
