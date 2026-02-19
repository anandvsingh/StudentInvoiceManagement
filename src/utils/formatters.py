"""
Formatting helpers — currency (Indian ₹) and date display.
"""

from datetime import date, datetime


def format_currency(amount: float) -> str:
    """Format *amount* in Indian numbering style: ₹1,29,650.00

    Indian system groups the last three digits, then every two digits:
    1,00,000 = 1 lakh; 1,00,00,000 = 1 crore.
    """
    if amount < 0:
        return f"-{format_currency(-amount)}"

    integer_part = int(amount)
    decimal_part = f"{amount:.2f}".split(".")[1]

    s = str(integer_part)
    if len(s) <= 3:
        formatted = s
    else:
        # Last 3 digits
        last3 = s[-3:]
        rest = s[:-3]
        # Group remaining digits in pairs from right
        groups = []
        while rest:
            groups.append(rest[-2:])
            rest = rest[:-2]
        groups.reverse()
        formatted = ",".join(groups) + "," + last3

    return f"₹{formatted}.{decimal_part}"


def format_date(value: date | datetime | None, fmt: str = "%d/%b/%Y") -> str:
    """Format a date/datetime for display.  Returns '' for None."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime(fmt)
