import csv
from pathlib import Path

from orders.model import Order


class CsvOrderRepository:
    """Keeps orders in a CSV file so local runs survive a restart."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def save(self, order: Order) -> None:
        # The csv module needs newline="" so it can write its own line endings.
        with self._path.open("a", newline="", encoding="utf-8") as handle:
            csv.writer(handle).writerow([order.order_id, order.customer_id, order.status])

    def get(self, order_id: str) -> Order | None:
        if not self._path.exists():
            return None
        with self._path.open(newline="", encoding="utf-8") as handle:
            for row in csv.reader(handle):
                if row[0] == order_id:
                    return Order(row[0], row[1], row[2])
        return None
