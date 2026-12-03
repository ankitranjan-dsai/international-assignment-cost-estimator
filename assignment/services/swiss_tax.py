"""Hypothetical Swiss income tax for a single Zurich (city) resident, tax period 2026.

This is an approximation used to size the employee's hypothetical tax in a
tax-equalised package. It is NOT a tax return. Decision D-07 and D-11 in
docs/research_sources.md explain the choices.

What it models
- Federal direct tax, single-person tariff (ESTV circular 2-215-D-2025). Taxable
  income is cut down to the CHF 100 below and the annual tax is rounded down to
  5 centimes.
- Zurich cantonal tax: the basic tariff (section 35 Tax Act) gives the simple
  tax, multiplied by 95%.
- City of Zurich municipal tax: the same simple tax multiplied by 119%.
- No church tax, as the brief says.
- Deductions: employee social security (taken off first to reach net salary),
  professional costs (3% of net salary, CHF 2,000 to CHF 4,000), and the
  insurance-premium deduction for a single person who pays into a second pillar
  (CHF 2,900 cantonal, CHF 1,800 federal).

What it leaves out
- BVG (second pillar) deductions, pillar 3a, commuting and any other personal
  deductions. Ignoring the BVG deduction makes the hypothetical tax slightly
  high, so the employer cost shown is slightly low.
- Wealth tax, capital items and any income other than salary and bonus.

Supported range: salary plus bonus from CHF 50,000 to CHF 500,000 a year. Inside
that range the federal result can be checked row by row against the official
ESTV lookup table; outside it the app declines to calculate.
"""

from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from .currency import to_decimal

SUPPORTED_MIN_CHF = Decimal("50000")
SUPPORTED_MAX_CHF = Decimal("500000")

# Federal tariff, single persons. (lower bound, tax at the bound, CHF per extra 100)
FEDERAL_BRACKETS = [
    (Decimal("15200"), Decimal("0.00"), Decimal("0.77")),
    (Decimal("33200"), Decimal("138.60"), Decimal("0.88")),
    (Decimal("43500"), Decimal("229.20"), Decimal("2.64")),
    (Decimal("58000"), Decimal("612.00"), Decimal("2.97")),
    (Decimal("76200"), Decimal("1152.50"), Decimal("5.94")),
    (Decimal("82100"), Decimal("1502.95"), Decimal("6.60")),
    (Decimal("108900"), Decimal("3271.75"), Decimal("8.80")),
    (Decimal("141500"), Decimal("6140.55"), Decimal("11.00")),
    (Decimal("185100"), Decimal("10936.55"), Decimal("13.20")),
    (Decimal("793900"), Decimal("91298.15"), Decimal("13.20")),
]
FEDERAL_FLAT_FROM = Decimal("794000")
FEDERAL_FLAT_RATE = Decimal("0.115")

# Zurich basic tariff: (width of band in CHF, rate). The last band has no width.
ZURICH_BANDS = [
    (Decimal("7000"), Decimal("0.00")),
    (Decimal("5000"), Decimal("0.02")),
    (Decimal("4800"), Decimal("0.03")),
    (Decimal("8000"), Decimal("0.04")),
    (Decimal("9700"), Decimal("0.05")),
    (Decimal("11200"), Decimal("0.06")),
    (Decimal("13100"), Decimal("0.07")),
    (Decimal("17600"), Decimal("0.08")),
    (Decimal("34000"), Decimal("0.09")),
    (Decimal("33700"), Decimal("0.10")),
    (Decimal("53300"), Decimal("0.11")),
    (Decimal("69300"), Decimal("0.12")),
]
ZURICH_TOP_RATE = Decimal("0.13")  # above the last band (CHF 266,700)

CANTONAL_MULTIPLIER = Decimal("0.95")
COMMUNAL_MULTIPLIER = Decimal("1.19")  # City of Zurich

PROFESSIONAL_RATE = Decimal("0.03")
PROFESSIONAL_MIN = Decimal("2000")
PROFESSIONAL_MAX = Decimal("4000")
INSURANCE_ZURICH = Decimal("2900")
INSURANCE_FEDERAL = Decimal("1800")

ZERO = Decimal("0")
HUNDRED = Decimal("100")
FIVE_RAPPEN = Decimal("0.05")


class SwissTaxError(ValueError):
    """Raised when the income is outside what this approximation supports."""


@dataclass(frozen=True)
class SwissTaxResult:
    gross_income: Decimal
    employee_social_security: Decimal
    net_salary: Decimal
    professional_costs: Decimal
    insurance_zurich: Decimal
    insurance_federal: Decimal
    taxable_income_zurich: Decimal
    taxable_income_federal: Decimal
    federal_tax: Decimal
    simple_state_tax: Decimal
    cantonal_tax: Decimal
    communal_tax: Decimal

    @property
    def total_income_tax(self) -> Decimal:
        return self.federal_tax + self.cantonal_tax + self.communal_tax


def _round_down(value: Decimal, step: Decimal) -> Decimal:
    return (value / step).to_integral_value(rounding=ROUND_DOWN) * step


def federal_tax_unrounded(taxable_income) -> Decimal:
    """Federal tax by the official formula, before the 5-centime rounding.

    This is the figure printed in the ESTV lookup table, which makes it the
    right thing to compare against the table.
    """
    income = _round_down(to_decimal(taxable_income), HUNDRED)
    if income < FEDERAL_BRACKETS[0][0]:
        return Decimal("0.00")
    if income >= FEDERAL_FLAT_FROM:
        return income * FEDERAL_FLAT_RATE
    for lower, base, rate in reversed(FEDERAL_BRACKETS):
        if income >= lower:
            return base + (income - lower) / HUNDRED * rate
    raise AssertionError("unreachable")  # pragma: no cover


def federal_tax(taxable_income) -> Decimal:
    """Annual federal tax, rounded down to 5 centimes as the tariff footnote says."""
    return _round_down(federal_tax_unrounded(taxable_income), FIVE_RAPPEN)


def zurich_simple_tax(taxable_income) -> Decimal:
    """Zurich simple state tax (100%) from the basic tariff, exact."""
    remaining = max(ZERO, to_decimal(taxable_income))
    tax = ZERO
    for width, rate in ZURICH_BANDS:
        slice_ = min(remaining, width)
        tax += slice_ * rate
        remaining -= slice_
        if remaining <= 0:
            return tax
    return tax + remaining * ZURICH_TOP_RATE


def professional_costs(net_salary) -> Decimal:
    raw = to_decimal(net_salary) * PROFESSIONAL_RATE
    return min(PROFESSIONAL_MAX, max(PROFESSIONAL_MIN, raw))


def check_supported(gross_income) -> Decimal:
    gross = to_decimal(gross_income)
    if not (SUPPORTED_MIN_CHF <= gross <= SUPPORTED_MAX_CHF):
        raise SwissTaxError(
            "The hypothetical Swiss tax is only estimated for salary plus bonus "
            f"between CHF {SUPPORTED_MIN_CHF:,.0f} and CHF {SUPPORTED_MAX_CHF:,.0f} a year."
        )
    return gross


def hypothetical_swiss_tax(gross_income_chf, employee_social_security_chf) -> SwissTaxResult:
    """Hypothetical federal, cantonal and communal tax on salary plus bonus.

    `employee_social_security_chf` is passed in (rather than calculated here) so
    the tax module stays independent of the social security module and the same
    figure is deducted once.
    """
    gross = check_supported(gross_income_chf)
    social = to_decimal(employee_social_security_chf)
    if social < 0 or social > gross:
        raise SwissTaxError("Employee social security must be between zero and the gross income.")

    net_salary = gross - social
    prof = professional_costs(net_salary)
    taxable_zh = max(ZERO, net_salary - prof - INSURANCE_ZURICH)
    taxable_fed = max(ZERO, net_salary - prof - INSURANCE_FEDERAL)

    simple = zurich_simple_tax(taxable_zh)
    return SwissTaxResult(
        gross_income=gross,
        employee_social_security=social,
        net_salary=net_salary,
        professional_costs=prof,
        insurance_zurich=INSURANCE_ZURICH,
        insurance_federal=INSURANCE_FEDERAL,
        taxable_income_zurich=taxable_zh,
        taxable_income_federal=taxable_fed,
        federal_tax=federal_tax(taxable_fed),
        simple_state_tax=simple,
        cantonal_tax=simple * CANTONAL_MULTIPLIER,
        communal_tax=simple * COMMUNAL_MULTIPLIER,
    )
