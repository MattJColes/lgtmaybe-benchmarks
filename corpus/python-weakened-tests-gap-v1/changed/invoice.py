"""Invoice totals formatted for display."""


def format_total(cents: int, symbol: str = "$") -> str:
    """Format a total in cents, for example -250 -> "-$2.50".

    ``symbol`` is the currency sign, placed after any minus sign.
    """
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{symbol}{cents // 100}.{cents % 100:02d}"
