"""UK income tax for the 2026/27 tax year (England, Wales and Northern Ireland rates).

The brief asks for 2026/27 rates in both assignment years (decision D-01).
Amounts stay as exact `Decimal` values; the caller rounds for display.

Rules (register entries UK-01 and UK-02):
- Personal Allowance GBP 12,570, reduced by GBP 1 for every GBP 2 of adjusted
  net income above GBP 100,000 and nil from GBP 125,140.
- Basic rate 20% on the first GBP 37,700 of taxable income.
- Higher rate 40% on taxable income above that, up to GBP 125,140.
- Additional rate 45% on taxable income above GBP 125,140.

Adjusted net income is taken to equal total income because the estimator has no
pension, Gift Aid or other adjustments to deduct. The taper is not rounded to
whole pounds; that is a documented assumption.
"""

from dataclasses import dataclass
from decimal import Decimal

from .currency import to_decimal

PERSONAL_ALLOWANCE = Decimal("12570")
TAPER_START = Decimal("100000")
TAPER_RATE = Decimal("0.5")  # allowance lost per GBP of income above the start

BASIC_RATE = Decimal("0.20")
HIGHER_RATE = Decimal("0.40")
ADDITIONAL_RATE = Decimal("0.45")

BASIC_BAND = Decimal("37700")  # taxable income taxed at the basic rate
ADDITIONAL_THRESHOLD = Decimal("125140")  # taxable income where 45% starts

ZERO = Decimal("0")


@dataclass(frozen=True)
class TaxBreakdown:
    income: Decimal
    personal_allowance: Decimal
    taxable_income: Decimal
    basic_amount: Decimal
    higher_amount: Decimal
    additional_amount: Decimal
    basic_tax: Decimal
    higher_tax: Decimal
    additional_tax: Decimal
    total_tax: Decimal


def personal_allowance(income) -> Decimal:
    """Personal Allowance after the taper for the given income."""
    income = to_decimal(income)
    if income <= TAPER_START:
        return PERSONAL_ALLOWANCE
    reduction = (income - TAPER_START) * TAPER_RATE
    return max(ZERO, PERSONAL_ALLOWANCE - reduction)


def tax_breakdown(income) -> TaxBreakdown:
    """Income tax on `income`, split into the three rate bands."""
    income = to_decimal(income)
    if income < 0:
        raise ValueError("Income cannot be negative.")
    allowance = personal_allowance(income)
    taxable = max(ZERO, income - allowance)

    basic_amount = min(taxable, BASIC_BAND)
    higher_amount = max(ZERO, min(taxable, ADDITIONAL_THRESHOLD) - BASIC_BAND)
    additional_amount = max(ZERO, taxable - ADDITIONAL_THRESHOLD)

    basic_tax = basic_amount * BASIC_RATE
    higher_tax = higher_amount * HIGHER_RATE
    additional_tax = additional_amount * ADDITIONAL_RATE
    return TaxBreakdown(
        income=income,
        personal_allowance=allowance,
        taxable_income=taxable,
        basic_amount=basic_amount,
        higher_amount=higher_amount,
        additional_amount=additional_amount,
        basic_tax=basic_tax,
        higher_tax=higher_tax,
        additional_tax=additional_tax,
        total_tax=basic_tax + higher_tax + additional_tax,
    )


def income_tax(income) -> Decimal:
    """Total UK income tax on `income` (unrounded)."""
    return tax_breakdown(income).total_tax
