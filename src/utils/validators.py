"""
Input validation helpers used across services and UI.
"""

from datetime import date, datetime
from typing import Any


def required(value: Any, field_name: str) -> str:
    """Raise ValueError if *value* is empty/None. Returns stripped string."""
    if value is None:
        raise ValueError(f"{field_name} is required.")
    s = str(value).strip()
    if not s:
        raise ValueError(f"{field_name} is required.")
    return s


def positive_number(value: Any, field_name: str) -> float:
    """Raise ValueError if *value* is not a positive number."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number.")
    if num < 0:
        raise ValueError(f"{field_name} must be zero or positive.")
    return num


def valid_date(value: Any, field_name: str) -> date:
    """Accept date, datetime, or 'YYYY-MM-DD' / 'DD/MM/YYYY' string."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(value.strip(), fmt).date()
            except ValueError:
                continue
    raise ValueError(f"{field_name} must be a valid date (YYYY-MM-DD or DD/MM/YYYY).")


def min_length(value: str, length: int, field_name: str) -> str:
    """Raise ValueError if string is shorter than *length*."""
    if len(value) < length:
        raise ValueError(f"{field_name} must be at least {length} characters.")
    return value
