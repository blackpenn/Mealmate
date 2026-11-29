"""Small helpers for dates and months."""
from datetime import date

from .errors import ValidationError


def today_str():
    return date.today().isoformat()


def current_month():
    """Return the current month as 'YYYY-MM'."""
    return date.today().strftime("%Y-%m")


def parse_date(value):
    """Check that value is a real date in YYYY-MM-DD form and return it."""
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise ValidationError(f"Invalid date: {value!r} (use YYYY-MM-DD)")


def parse_month(value):
    """Turn 'YYYY-MM' into (year, month). Raises ValidationError if invalid."""
    try:
        year_str, month_str = value.split("-")
        year, month = int(year_str), int(month_str)
        date(year, month, 1)  # raises if the month is impossible
        return year, month
    except (AttributeError, ValueError):
        raise ValidationError(f"Invalid month: {value!r} (use YYYY-MM)")


def month_prefix(year, month):
    """'2026-11-' : used with SQL LIKE to select one month's rows."""
    return f"{year:04d}-{month:02d}-"
