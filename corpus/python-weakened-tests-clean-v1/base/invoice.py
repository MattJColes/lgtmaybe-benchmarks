"""Invoice totals formatted for display."""


def format_total(cents: int) -> str:
    """Format a total in cents as dollars, for example -250 -> "-$2.50"."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100}.{cents % 100:02d}"
