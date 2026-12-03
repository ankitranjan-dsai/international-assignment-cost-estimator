"""Display helpers: pounds, Swiss francs and multiples, always to two decimals."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template

register = template.Library()
CENT = Decimal("0.01")


def _dec(value):
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _format(value, prefix, negative_style="minus"):
    number = _dec(value)
    if number is None:
        return ""
    number = number.quantize(CENT, rounding=ROUND_HALF_UP)
    sign = "−" if number < 0 else ""
    return f"{sign}{prefix}{abs(number):,.2f}"


@register.filter
def gbp(value):
    """1234.5 -> £1,234.50"""
    return _format(value, "£")


@register.filter
def chf(value):
    """1234.5 -> CHF 1,234.50"""
    return _format(value, "CHF ")


@register.filter
def neg_gbp(value):
    """Show a positive deduction as a negative pound amount."""
    number = _dec(value)
    return _format(-number, "£") if number is not None else ""


@register.filter
def multiple(value):
    """1.8163 -> 1.82×"""
    number = _dec(value)
    if number is None:
        return ""
    return f"{number.quantize(CENT, rounding=ROUND_HALF_UP):,.2f}×"


@register.filter
def bar_percent(value):
    """Place a cost multiple on a 1.0x to 3.0x scale as a 0 to 100 width."""
    number = _dec(value)
    if number is None:
        return 0
    share = (number - 1) / Decimal(2) * 100
    return int(max(Decimal(0), min(Decimal(100), share)))

