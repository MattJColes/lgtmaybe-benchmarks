"""Shows prices."""

from __future__ import annotations


def format_pounds(pence: int) -> str:
    return f"£{pence // 100:,}.{pence % 100:02d}"
