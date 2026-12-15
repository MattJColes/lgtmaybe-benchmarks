from pathlib import Path

from orders.adapters.csv_file import CsvOrderRepository
from orders.adapters.memory import InMemoryOrderRepository
from orders.ports import OrderRepository


def repository(path: Path | None = None) -> OrderRepository:
    if path is None:
        return InMemoryOrderRepository()
    return CsvOrderRepository(path)
