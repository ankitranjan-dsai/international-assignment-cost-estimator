"""Assignment cost estimate for Year 1, Year 2 and combined.

Employer cost = home pay + assignment benefits + employer-paid host tax
+ applicable employer charges - hypothetical deductions.

The cost multiple is the employer cost divided by home pay. Immigration fees
are not included here (decision D-10).

Order of work for each year:
1. Convert salary and bonus to pounds (CHF / rate, rounded to pence).
2. Work out hypothetical Swiss social security and tax in francs, convert each
   line to pounds and round to pence. These are withheld from the employee, so
   they come off the employer cost once.
3. Classify the benefits and work out the taxable part.
4. I = net home pay after the hypothetical deductions + taxable benefits.
5. Solve T = UKTax(I + T) by iteration. T is the employer-paid UK tax.
6. Add the employer charges for the chosen social security scenario.
7. Round every displayed line to pence. Totals are sums of the rounded lines,
   so what is on screen always adds up.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from . import benefits as ben
from . import social_security as ss
from .currency import chf_to_gbp, gbp_to_chf, money, to_decimal, validate_rate
from .gross_up import GrossUpResult, gross_up
from .sources import get_sources
from .swiss_tax import SwissTaxResult, hypothetical_swiss_tax
from .uk_tax import TaxBreakdown, income_tax, tax_breakdown

ZERO = Decimal("0.00")
SUPPORTED_START = date(2026, 4, 6)
SUPPORTED_END = date(2028, 4, 5)
MULTIPLE_PLACES = Decimal("0.0001")


class EstimateError(ValueError):
    """Raised when the inputs fall outside what the estimator supports."""


@dataclass(frozen=True)
class AssignmentInputs:
    salary_chf: Decimal
    bonus_chf: Decimal
    monthly_housing_gbp: Decimal
    cash_allowance_chf: Decimal
    moving_gbp: Decimal
    temporary_accommodation_gbp: Decimal
    fx_rate: Decimal  # Swiss francs per GBP 1
    scenario: str = ss.SCENARIO_PDA1
    cash_treatment: str = ben.TREAT_TAXABLE
    moving_treatment: str = ben.TREAT_QUALIFYING
    temporary_treatment: str = ben.TREAT_QUALIFYING
    start_date: date = SUPPORTED_START
    end_date: date = SUPPORTED_END


@dataclass(frozen=True)
class Line:
    key: str
    label: str
    year1: Decimal
    year2: Decimal
    tax_class: str = ""
    classification: str = ""
    note: str = ""
    sources: tuple = ()

    @property
    def combined(self) -> Decimal:
        return self.year1 + self.year2


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    lines: tuple
    total_label: str
    effect: str  # "adds to" or "reduces" the employer cost

    @property
    def year1(self) -> Decimal:
        return sum((line.year1 for line in self.lines), ZERO)

    @property
    def year2(self) -> Decimal:
        return sum((line.year2 for line in self.lines), ZERO)

    @property
    def combined(self) -> Decimal:
        return self.year1 + self.year2


@dataclass(frozen=True)
class YearWorkings:
    number: int
    label: str
    tax_year: str
    salary_chf: Decimal
    bonus_chf: Decimal
    salary_gbp: Decimal
    bonus_gbp: Decimal
    social: ss.SwissSocialSecurity
    swiss: SwissTaxResult
    deductions: dict
    benefits: list
    net_home_pay: Decimal
    taxable_benefits: Decimal
    initial_income: Decimal
    gross_up: GrossUpResult
    initial_tax: Decimal
    tax_on_tax: Decimal
    host_tax: Decimal
    uk_breakdown: TaxBreakdown
    employer_charges: dict
    home_pay: Decimal
    benefits_total: Decimal
    deductions_total: Decimal
    charges_total: Decimal
    employer_cost: Decimal
    multiple: Decimal


@dataclass(frozen=True)
class CostEstimate:
    inputs: AssignmentInputs
    sections: tuple
    years: tuple
    home_pay: tuple  # (year1, year2, combined)
    employer_cost: tuple
    cost_multiple: tuple
    employer_cost_chf: tuple
    assumptions: tuple
    warnings: tuple
    sources: tuple
    conversions: tuple = field(default_factory=tuple)


def assignment_months(start: date, end: date) -> int:
    """Whole months from `start` to the day after `end` (6 Apr 2026 to 5 Apr 2028 is 24)."""
    if end < start:
        raise EstimateError("The end date must be after the start date.")
    from datetime import timedelta

    after = end + timedelta(days=1)
    months = (after.year - start.year) * 12 + (after.month - start.month)
    if after.day < start.day:
        months -= 1
    return months


def validate_dates(start: date, end: date) -> None:
    if start != SUPPORTED_START or end != SUPPORTED_END:
        raise EstimateError(
            "This estimator covers one period only: 6 April 2026 to 5 April 2028, "
            "the UK tax years 2026/27 and 2027/28. Other dates are not supported."
        )


def _validate(inputs: AssignmentInputs) -> None:
    for name in (
        "salary_chf", "bonus_chf", "monthly_housing_gbp", "cash_allowance_chf",
        "moving_gbp", "temporary_accommodation_gbp",
    ):
        if to_decimal(getattr(inputs, name)) < 0:
            raise EstimateError("Amounts cannot be negative.")
    validate_rate(inputs.fx_rate)
    if inputs.scenario not in (ss.SCENARIO_PDA1, ss.SCENARIO_UK_NIC):
        raise EstimateError("Unknown social security scenario.")
    for treatment in (inputs.cash_treatment, inputs.moving_treatment, inputs.temporary_treatment):
        if treatment not in (ben.TREAT_TAXABLE, ben.TREAT_QUALIFYING):
            raise EstimateError("Unknown benefit treatment.")
    validate_dates(inputs.start_date, inputs.end_date)


def _tax_year_label(first_year: int) -> str:
    return f"{first_year}/{(first_year + 1) % 100:02d}"


def _year_workings(inputs: AssignmentInputs, number: int) -> YearWorkings:
    rate = validate_rate(inputs.fx_rate)
    first_year = inputs.start_date.year + (number - 1)
    tax_year = _tax_year_label(first_year)
    period_start = date(first_year, 4, 6)
    period_end = date(first_year + 1, 4, 5)
    # Day is written from the integer: the "%-d" strftime flag does not exist on Windows.
    label = (
        f"Year {number} ({period_start.day} {period_start:%b %Y} "
        f"to {period_end.day} {period_end:%b %Y})"
    )

    salary_chf = money(inputs.salary_chf)
    bonus_chf = money(inputs.bonus_chf)
    salary_gbp = chf_to_gbp(salary_chf, rate)
    bonus_gbp = chf_to_gbp(bonus_chf, rate)
    home_pay = salary_gbp + bonus_gbp

    # Hypothetical Swiss deductions, worked in francs then converted line by line.
    social = ss.swiss_social_security(salary_chf + bonus_chf)
    swiss = hypothetical_swiss_tax(salary_chf + bonus_chf, social.employee_total)
    deductions = {
        "federal": chf_to_gbp(money(swiss.federal_tax), rate),
        "cantonal": chf_to_gbp(money(swiss.cantonal_tax), rate),
        "communal": chf_to_gbp(money(swiss.communal_tax), rate),
        "social_security": chf_to_gbp(social.employee_total, rate),
    }
    deductions_total = sum(deductions.values(), ZERO)
    net_home_pay = home_pay - deductions_total

    # Benefits. The one-off items fall in Year 1 only; housing recurs each year.
    one_off = number == 1
    lines = ben.build_benefits(
        annual_housing_gbp=to_decimal(inputs.monthly_housing_gbp) * 12,
        cash_allowance_gbp=chf_to_gbp(inputs.cash_allowance_chf, rate) if one_off else 0,
        moving_gbp=inputs.moving_gbp if one_off else 0,
        temporary_accommodation_gbp=inputs.temporary_accommodation_gbp if one_off else 0,
        cash_treatment=inputs.cash_treatment,
        moving_treatment=inputs.moving_treatment,
        temporary_treatment=inputs.temporary_treatment,
    )
    benefits_total = ben.amount_total(lines)
    taxable_benefits = ben.taxable_total(lines)

    initial_income = net_home_pay + taxable_benefits
    result = gross_up(initial_income, income_tax)
    initial_tax = money(result.initial_tax)
    host_tax = money(result.total_tax)
    tax_on_tax = host_tax - initial_tax
    breakdown = tax_breakdown(result.grossed_up_income)

    # Employer charges for the chosen social security scenario.
    if inputs.scenario == ss.SCENARIO_PDA1:
        charges = {
            "swiss_employer": chf_to_gbp(social.employer_total, rate),
            "uk_class_1": ZERO,
            "uk_class_1a": ZERO,
        }
    else:
        class_1_base = home_pay + sum(
            (line.taxable for line in lines if line.nic == ben.NIC_CLASS_1), ZERO
        )
        class_1a_base = sum((line.taxable for line in lines if line.nic == ben.NIC_CLASS_1A), ZERO)
        charges = {
            "swiss_employer": ZERO,
            "uk_class_1": money(ss.uk_employer_class_1(class_1_base)),
            "uk_class_1a": money(ss.uk_class_1a(class_1a_base)),
        }
    charges_total = sum(charges.values(), ZERO)

    employer_cost = home_pay + benefits_total + host_tax + charges_total - deductions_total
    multiple = (employer_cost / home_pay).quantize(MULTIPLE_PLACES, rounding=ROUND_HALF_UP)
    return YearWorkings(
        number=number, label=label, tax_year=tax_year,
        salary_chf=salary_chf, bonus_chf=bonus_chf, salary_gbp=salary_gbp, bonus_gbp=bonus_gbp,
        social=social, swiss=swiss, deductions=deductions, benefits=lines,
        net_home_pay=net_home_pay, taxable_benefits=taxable_benefits,
        initial_income=initial_income, gross_up=result, initial_tax=initial_tax,
        tax_on_tax=tax_on_tax, host_tax=host_tax, uk_breakdown=breakdown,
        employer_charges=charges, home_pay=home_pay, benefits_total=benefits_total,
        deductions_total=deductions_total, charges_total=charges_total,
        employer_cost=employer_cost, multiple=multiple,
    )


def _pair(y1, y2, getter):
    return getter(y1), getter(y2)


def estimate(inputs: AssignmentInputs) -> CostEstimate:
    """Run the full two-year estimate."""
    _validate(inputs)
    y1 = _year_workings(inputs, 1)
    y2 = _year_workings(inputs, 2)
    pda1 = inputs.scenario == ss.SCENARIO_PDA1

    home_lines = (
        Line("salary", "Base salary", y1.salary_gbp, y2.salary_gbp,
             note="Swiss franc salary divided by the exchange rate.", sources=()),
        Line("bonus", "Bonus", y1.bonus_gbp, y2.bonus_gbp,
             note="Annual bonus, assumed paid in each year.", sources=()),
    )

    benefit_lines = []
    for index, first in enumerate(y1.benefits):
        second = y2.benefits[index]
        benefit_lines.append(
            Line(first.key, first.label, first.amount, second.amount,
                 tax_class=first.tax_class, classification=first.classification,
                 note=first.note, sources=first.sources)
        )

    charge_lines = [
        Line("uk_initial_tax", "UK income tax before gross-up", y1.initial_tax, y2.initial_tax,
             note="Tax on the net home pay plus taxable benefits.", sources=("UK-01", "UK-02", "TE-01")),
        Line("uk_tax_on_tax", "Extra UK income tax from paying the tax (tax on tax)",
             y1.tax_on_tax, y2.tax_on_tax,
             note="The employer-paid tax is itself taxable, so it is solved by iteration.",
             sources=("TE-01", "TE-04")),
    ]
    if pda1:
        charge_lines.append(Line(
            "swiss_employer_ss", "Swiss employer social security (AHV, IV, EO, ALV)",
            y1.employer_charges["swiss_employer"], y2.employer_charges["swiss_employer"],
            note="Employer share on salary and bonus. Swiss cover continues under a PDA1.",
            sources=("SS-01", "SS-03", "SS-04", "SW-01", "SW-02", "SW-04")))
    else:
        charge_lines.append(Line(
            "uk_class_1", "UK employer Class 1 National Insurance (indicative)",
            y1.employer_charges["uk_class_1"], y2.employer_charges["uk_class_1"],
            note="15% above the GBP 5,000 threshold. Indicative fallback only.",
            sources=("UK-03", "RL-06")))
        charge_lines.append(Line(
            "uk_class_1a", "UK employer Class 1A National Insurance (indicative)",
            y1.employer_charges["uk_class_1a"], y2.employer_charges["uk_class_1a"],
            note="15% on taxable relocation benefits that are not Class 1 earnings.",
            sources=("UK-03", "RL-07")))

    deduction_lines = (
        Line("hyp_federal", "Hypothetical Swiss federal tax",
             y1.deductions["federal"], y2.deductions["federal"],
             note="Withheld from the employee, so it reduces the employer cost.",
             sources=("CH-01", "CH-02", "CH-04")),
        Line("hyp_cantonal", "Hypothetical Zurich cantonal tax",
             y1.deductions["cantonal"], y2.deductions["cantonal"],
             note="95% of the simple state tax.", sources=("CH-05", "CH-06", "CH-07")),
        Line("hyp_communal", "Hypothetical City of Zurich municipal tax",
             y1.deductions["communal"], y2.deductions["communal"],
             note="119% of the simple state tax. No church tax.", sources=("CH-05", "CH-08")),
        Line("hyp_ss", "Hypothetical Swiss social security (employee share)",
             y1.deductions["social_security"], y2.deductions["social_security"],
             note="AHV, IV, EO and ALV. BVG is not included.", sources=("SW-01", "SW-02", "SW-04")),
    )

    sections = (
        Section("home_pay", "Home Pay", home_lines, "Total home pay", "adds to"),
        Section("benefits", "Assignment Benefits", tuple(benefit_lines), "Total assignment benefits", "adds to"),
        Section("host_tax", "Host Tax and Employer Charges", tuple(charge_lines),
                "Total host tax and employer charges", "adds to"),
        Section("deductions", "Deductions", deduction_lines, "Total hypothetical deductions", "reduces"),
    )

    home = (y1.home_pay, y2.home_pay, y1.home_pay + y2.home_pay)
    cost = (y1.employer_cost, y2.employer_cost, y1.employer_cost + y2.employer_cost)
    multiples = tuple(
        (c / h).quantize(MULTIPLE_PLACES, rounding=ROUND_HALF_UP) for c, h in zip(cost, home)
    )
    rate = validate_rate(inputs.fx_rate)
    cost_chf = tuple(gbp_to_chf(value, rate) for value in cost)

    months = assignment_months(inputs.start_date, inputs.end_date)
    warnings = []
    if months >= 24:
        warnings.append(
            f"The assignment is {months} months. Staying in the Swiss system is allowed when the "
            "anticipated duration does not exceed 24 months, so this is within the limit, but any "
            "extension would need both countries to agree. Confirm that the PDA1 certificate will be issued."
        )
    if not pda1:
        warnings.append(
            "UK National Insurance is shown as an indicative fallback. Whether it applies depends on "
            "the certificate of coverage."
        )
    assumptions = (
        "Both years use the UK 2026/27 rates and thresholds, as the brief instructs.",
        "The employee is UK tax resident in both years and Swiss tax residence ends.",
        "The hypothetical Swiss tax is an approximation for a single Zurich (city) resident with no "
        "church tax. It is not a tax return.",
        "The exchange rate is fixed at the entered CHF per GBP 1 for both years.",
        "Immigration fees are not included in the cost table. See the Immigration Assessment tab.",
        "Employment Allowance and the Apprenticeship Levy are not applied.",
    )
    used = {"UK-01", "UK-02", "UK-03", "TE-01", "TE-04", "TE-06", "RL-01", "RL-02", "RL-03", "RL-04",
            "RL-05", "SS-01", "SS-03", "SS-04", "SS-05", "CH-01", "CH-02", "CH-04", "CH-05", "CH-06", "CH-07", "CH-08",
            "SW-01", "SW-02", "SW-04"}
    if not pda1:
        used |= {"RL-06", "RL-07"}
    ordered = sorted(used)
    return CostEstimate(
        inputs=inputs, sections=sections, years=(y1, y2), home_pay=home, employer_cost=cost,
        cost_multiple=multiples, employer_cost_chf=cost_chf, assumptions=assumptions,
        warnings=tuple(warnings), sources=tuple(get_sources(*ordered)),
    )
