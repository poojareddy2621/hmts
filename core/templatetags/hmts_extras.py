"""Custom template filters for HMTS."""
from django import template

register = template.Library()


@register.filter(name="inr")
def inr(value):
    """Format a number as Indian Rupee with Indian-style grouping (lakh/crore).
    Example: 1234567.5 -> '₹12,34,567.50'
    """
    try:
        amt = float(value or 0)
    except (TypeError, ValueError):
        return "₹0.00"
    negative = amt < 0
    amt = abs(amt)
    int_part, dec_part = f"{amt:.2f}".split(".")
    # Indian grouping: last 3 digits, then groups of 2
    if len(int_part) <= 3:
        grouped = int_part
    else:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        # split rest into groups of 2 from the right
        chunks = []
        while len(rest) > 2:
            chunks.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            chunks.insert(0, rest)
        grouped = ",".join(chunks) + "," + last3
    sign = "-" if negative else ""
    return f"{sign}₹{grouped}.{dec_part}"
