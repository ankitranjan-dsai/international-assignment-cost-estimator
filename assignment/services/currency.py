"""Money rounding and Swiss franc / pound conversion.

All amounts are `Decimal`. The exchange rate is quoted as CHF per GBP 1, so a
franc amount is converted to pounds by dividing by the rate (GBP 1 = CHF 1.10
means CHF 110 = GBP 100). Results are rounded half-up to whole pence at the
point where a line is shown; calculations in between keep full precision.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

PENNY = Decimal("0.01")

# The rate must be a plausible CHF-per-GBP quote. These limits only stop typing
# mistakes (for example 110 instead of 1.10); they are not a market forecast.
MIN_RATE = Decimal("0.50")
MAX_RATE = Decimal("2.00")


class CurrencyError(ValueError):
    """Raised when an exchange rate or amount cannot be used."""


def to_decimal(value) -> Decimal:
    """Turn user input into a Decimal without going through binary floats."""
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, float):
        result = Decimal(str(value))
    else:
        try:
            result = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise CurrencyError(f"'{value}' is not a valid number.") from exc
    if not result.is_finite():
        raise CurrencyError("Numbers must be finite.")
    return result


def money(value) -> Decimal:
    """Round to whole pence (or centimes), half-up."""
    return to_decimal(value).quantize(PENNY, rounding=ROUND_HALF_UP)


def validate_rate(rate) -> Decimal:
    """Return the rate as a Decimal, or raise CurrencyError if it is unusable."""
    value = to_decimal(rate)
    if value <= 0:
        raise CurrencyError("The exchange rate must be greater than zero.")
    if not (MIN_RATE <= value <= MAX_RATE):
        raise CurrencyError(
            f"The exchange rate must be between {MIN_RATE} and {MAX_RATE} "
            "Swiss francs per pound."
        )
    return value


def chf_to_gbp(chf, rate) -> Decimal:
    """Convert Swiss francs to pounds (CHF divided by the CHF-per-GBP rate)."""
    return money(to_decimal(chf) / validate_rate(rate))


def gbp_to_chf(gbp, rate) -> Decimal:
    """Convert pounds to Swiss francs (GBP multiplied by the rate)."""
    return money(to_decimal(gbp) * validate_rate(rate))
