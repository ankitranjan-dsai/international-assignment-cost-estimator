"""Immigration assessment for the assignment.

Covers the work route (Senior or Specialist Worker, Global Business Mobility),
the business visit and ETA position, passport rules, employer obligations,
immigration costs and an illustrative timeline (register entries IM-01 to
IM-13 and VI-01 to VI-06). Every item returned carries its official source.

This is an indicative check. Eligibility is decided by the Home Office, so the
module never reports that a requirement is confirmed when it depends on
something only the employer or the Home Office can confirm (the occupation
code and going rate, the sponsor licence, the certificate of sponsorship).
"""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from .cost_estimator import EstimateError, assignment_months
from .currency import money, to_decimal
from .immigration_sources import get_immigration_sources

# Statuses used for the requirement checks.
MET = "met"
CONFIRM = "confirm"
NOT_MET = "not_met"
INFO = "info"

SPONSOR_LARGE = "large"
SPONSOR_SMALL = "small"
SPONSOR_CHOICES = (SPONSOR_LARGE, SPONSOR_SMALL)

PRIORITY_NONE = "none"
PRIORITY_STANDARD = "priority"
PRIORITY_SUPER = "super_priority"
PRIORITY_CHOICES = (PRIORITY_NONE, PRIORITY_STANDARD, PRIORITY_SUPER)

# Fees and thresholds (register IM-01 to IM-13). Pounds.
SALARY_THRESHOLD_BASE = Decimal("52500")
SALARY_THRESHOLD_NO_PRIOR_EMPLOYMENT = Decimal("73900")
PRIOR_EMPLOYMENT_MONTHS = 12
VISA_FEE_UP_TO_3_YEARS = Decimal("819")
VISA_FEE_OVER_3_YEARS = Decimal("1618")
IHS_PER_YEAR = Decimal("1035")
MAINTENANCE_FUNDS = Decimal("1270")
SPONSOR_LICENCE_LARGE = Decimal("1682")
SPONSOR_LICENCE_SMALL = Decimal("611")
COS_FEE = Decimal("525")
ISC_LARGE_FIRST = Decimal("1320")
ISC_LARGE_EXTRA = Decimal("660")
ISC_SMALL_FIRST = Decimal("480")
ISC_SMALL_EXTRA = Decimal("240")
PRIORITY_FEE = Decimal("500")
SUPER_PRIORITY_FEE = Decimal("1000")
ETA_FEE = Decimal("20")
STANDARD_VISITOR_FEE = Decimal("135")

MAX_SUPPORTED_MONTHS = 24
APPLY_EARLIEST_MONTHS = 3
USUAL_DECISION_DAYS = 21
PLANNING_BUFFER_DAYS = 14  # our planning assumption, not a rule
PERMISSION_EXTRA_DAYS = 14


class ImmigrationError(ValueError):
    """Raised when the inputs fall outside what the assessment supports."""


@dataclass(frozen=True)
class ImmigrationInputs:
    annual_salary_gbp: Decimal
    months_with_employer: int
    start_date: date
    end_date: date
    nationality: str = "CH"
    sponsor_size: str = SPONSOR_LARGE
    priority: str = PRIORITY_NONE
    today: date | None = None


@dataclass(frozen=True)
class Check:
    key: str
    label: str
    status: str
    detail: str
    sources: tuple = ()


@dataclass(frozen=True)
class CostLine:
    key: str
    label: str
    amount: Decimal
    payer: str
    note: str
    sources: tuple = ()


@dataclass(frozen=True)
class TimelineStep:
    label: str
    when: date | None
    detail: str
    sources: tuple = ()


@dataclass(frozen=True)
class ImmigrationAssessment:
    inputs: ImmigrationInputs
    months: int
    route: str
    checks: tuple
    required_costs: tuple
    optional_costs: tuple
    required_total: Decimal
    employer_only_total: Decimal
    policy_dependent_total: Decimal
    selected_options_total: Decimal
    total_with_selected_options: Decimal
    timeline: tuple
    timeline_is_illustrative: bool
    visits: tuple
    employer_duties: tuple
    warnings: tuple
    assumptions: tuple
    sources: tuple


# ---------------------------------------------------------------- calendar helpers

def add_months(day: date, months: int) -> date:
    """Calendar month arithmetic; a day that does not exist is moved to the month end."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


# ---------------------------------------------------------------- fee rules

def _check_months(months: int) -> None:
    if months < 1:
        raise ImmigrationError("The assignment must last at least one month.")
    if months > MAX_SUPPORTED_MONTHS:
        raise ImmigrationError(
            "This assessment covers assignments of up to 24 months. Use the official "
            "healthcare surcharge calculator for longer stays."
        )


def ihs_years(months: int) -> Decimal:
    """Years of Immigration Health Surcharge for a visa applied for from outside the UK.

    The charge follows the length of the visa, not the length of the certificate.
    A Senior or Specialist Worker is given the certificate period plus 14 days
    (register IM-13), so the visa is always a little longer than the assignment.
    The Immigration (Health Charge) Order 2015, article 4, charges the yearly
    amount for each full year, then half for a part year of 6 months or less and
    the full amount for a part year of more than 6 months (register IM-14).

    So a visa of 6 months or less is free from outside the UK (assignments of up
    to 5 months, because the extra 14 days would take 6 months over the line),
    and for 6 months or more the whole years count in full and the remaining
    months plus the extra 14 days count as half a year if the remainder is under
    6 months, or a full year if it is 6 months or more. A 24-month assignment
    therefore gives 2 years and 14 days of visa, which is 2.5 years of charge.
    The pattern beyond 24 months is not in our sources, so it is refused.
    """
    _check_months(months)
    if months < 6:
        return Decimal("0")
    whole, remainder = divmod(months, 12)
    return Decimal(whole) + (Decimal("0.5") if remainder < 6 else Decimal("1"))


def ihs_years_certificate_only(months: int) -> Decimal:
    """Years of charge if the visa ran for exactly the certificate period (no 14 days).

    Used only to show the user how much of the charge comes from the extra 14 days.
    """
    _check_months(months)
    if months <= 6:
        return Decimal("0")
    if months <= 12:
        return Decimal("1")
    if months <= 18:
        return Decimal("1.5")
    return Decimal("2")


def ihs_amount(months: int) -> Decimal:
    return money(ihs_years(months) * IHS_PER_YEAR)


def _ihs_note(months: int) -> str:
    years = ihs_years(months)
    if years == 0:
        return ("Not payable for a visa of 6 months or less applied for from outside the UK. "
                "The visa is the certificate period plus 14 days.")
    text = (f"£{IHS_PER_YEAR:,.0f} a year, charged for {years} years. The charge follows the length of the "
            "visa, which is the certificate period plus 14 days, and a part year of 6 months or less "
            "counts as half a year.")
    base = ihs_years_certificate_only(months)
    if base != years:
        text += (f" The 14 days add £{money((years - base) * IHS_PER_YEAR):,.2f}; on the certificate "
                 f"period alone the charge would be £{ihs_amount_certificate_only(months):,.2f}. "
                 "Check the amount in the official calculator before paying.")
    return text


def ihs_amount_certificate_only(months: int) -> Decimal:
    return money(ihs_years_certificate_only(months) * IHS_PER_YEAR)


def isc_periods(months: int) -> tuple[int, int]:
    """Return (first periods, extra 6-month periods). A started period counts in full."""
    if months < 6:
        return 0, 0
    extra = -(-max(0, months - 12) // 6)  # ceiling division
    return 1, extra


def isc_amount(months: int, sponsor_size: str) -> Decimal:
    if sponsor_size not in SPONSOR_CHOICES:
        raise ImmigrationError("Unknown sponsor size.")
    first, extra = isc_periods(months)
    if not first:
        return money(0)
    if sponsor_size == SPONSOR_LARGE:
        return money(ISC_LARGE_FIRST + ISC_LARGE_EXTRA * extra)
    return money(ISC_SMALL_FIRST + ISC_SMALL_EXTRA * extra)


def visa_fee(months: int) -> Decimal:
    """Application fee from outside the UK. Over 3 years costs more (IM-02)."""
    return money(VISA_FEE_UP_TO_3_YEARS if months <= 36 else VISA_FEE_OVER_3_YEARS)


# ---------------------------------------------------------------- validation

def _validate(inputs: ImmigrationInputs) -> int:
    if inputs.nationality != "CH":
        raise ImmigrationError("This assessment covers Swiss nationals only.")
    if inputs.sponsor_size not in SPONSOR_CHOICES:
        raise ImmigrationError("Unknown sponsor size.")
    if inputs.priority not in PRIORITY_CHOICES:
        raise ImmigrationError("Unknown priority option.")
    if to_decimal(inputs.annual_salary_gbp) < 0:
        raise ImmigrationError("Salary cannot be negative.")
    if inputs.months_with_employer < 0:
        raise ImmigrationError("Time with the employer cannot be negative.")
    try:
        months = assignment_months(inputs.start_date, inputs.end_date)
    except EstimateError as exc:
        raise ImmigrationError(str(exc)) from exc
    if months < 1:
        raise ImmigrationError("The assignment must last at least one month.")
    if months > MAX_SUPPORTED_MONTHS:
        raise ImmigrationError("This assessment covers assignments of up to 24 months.")
    return months


# ---------------------------------------------------------------- sections

def _checks(inputs: ImmigrationInputs, months: int) -> tuple:
    salary = money(inputs.annual_salary_gbp)
    no_prior_needed = salary >= SALARY_THRESHOLD_NO_PRIOR_EMPLOYMENT
    checks = []

    checks.append(Check(
        "route", "Route: Senior or Specialist Worker (Global Business Mobility)", CONFIRM,
        "This is the work route for an employee sent to the UK by their overseas employer. Whether the "
        "role counts as senior or specialist, and whether the UK business is a suitable sponsor, is for "
        "the employer and the Home Office to confirm.",
        get_immigration_sources("IM-01")))

    if salary >= SALARY_THRESHOLD_BASE:
        salary_status, salary_text = CONFIRM, (
            f"Salary of £{salary:,.2f} is above the £{SALARY_THRESHOLD_BASE:,.0f} minimum. The salary must also "
            "meet the going rate for the job, whichever is higher. The going rate depends on the occupation "
            "code, which this tool does not look up, so confirm it with the employer."
        )
    else:
        salary_status, salary_text = NOT_MET, (
            f"Salary of £{salary:,.2f} is below the £{SALARY_THRESHOLD_BASE:,.0f} minimum for this route."
        )
    checks.append(Check("salary", "Salary threshold", salary_status, salary_text,
                        get_immigration_sources("IM-01")))

    if no_prior_needed:
        prior_status, prior_text = MET, (
            f"Salary is £{SALARY_THRESHOLD_NO_PRIOR_EMPLOYMENT:,.0f} or more, so there is no minimum time "
            "with the employer outside the UK."
        )
    elif inputs.months_with_employer >= PRIOR_EMPLOYMENT_MONTHS:
        prior_status, prior_text = MET, (
            f"{inputs.months_with_employer} months with the employer meets the 12-month minimum that applies "
            f"below £{SALARY_THRESHOLD_NO_PRIOR_EMPLOYMENT:,.0f}."
        )
    else:
        prior_status, prior_text = NOT_MET, (
            f"Below £{SALARY_THRESHOLD_NO_PRIOR_EMPLOYMENT:,.0f} the employee must have worked for the "
            f"employer outside the UK for at least 12 months. {inputs.months_with_employer} months is not enough."
        )
    checks.append(Check("prior_employment", "Time with the employer outside the UK", prior_status,
                        prior_text, get_immigration_sources("IM-01")))

    stay_limit = "9 years in any 10" if no_prior_needed else "5 years in any 6"
    checks.append(Check(
        "max_stay", "Maximum stay on the route", MET,
        f"On the information given, a {months}-month assignment fits within the maximum of {stay_limit} "
        "that applies at this salary. Earlier time in the UK on this route would count towards that "
        "limit, and this tool cannot see it, so confirm the employee's history.",
        get_immigration_sources("IM-01")))

    checks.append(Check(
        "sponsor", "Sponsor licence and Certificate of Sponsorship", CONFIRM,
        "The UK business needs a sponsor licence that covers this route and must assign a Certificate of "
        "Sponsorship before the employee applies. Only the employer can confirm this.",
        get_immigration_sources("IM-05", "IM-12")))

    checks.append(Check(
        "maintenance", "Maintenance funds", CONFIRM,
        f"The employee needs at least £{MAINTENANCE_FUNDS:,.0f} in savings, unless exempt. The employer can "
        f"instead certify that it will cover the first month in the UK, up to £{MAINTENANCE_FUNDS:,.0f}.",
        get_immigration_sources("IM-04")))

    checks.append(Check(
        "passport", "Passport", CONFIRM,
        "The passport must be valid for the whole stay. Check the expiry date before applying.",
        get_immigration_sources("VI-03")))

    checks.append(Check(
        "timing", "When to apply", INFO,
        "An application can be made up to 3 months before the start date. The usual decision time from "
        "outside the UK is 3 weeks. Check the live processing times before booking travel.",
        get_immigration_sources("IM-01", "IM-09")))
    return tuple(checks)


def _costs(inputs: ImmigrationInputs, months: int):
    sponsor_note = "Paid by the sponsor. It must not be recovered from the worker."
    required = [
        CostLine("visa_fee", "Visa application fee (from outside the UK)", visa_fee(months),
                 "Employer or employee, as company policy decides",
                 "£819 for a stay of up to 3 years.", get_immigration_sources("IM-02")),
    ]
    required.append(CostLine(
        "ihs", "Immigration Health Surcharge", ihs_amount(months),
        "Employer or employee, as company policy decides",
        _ihs_note(months),
        get_immigration_sources("IM-03", "IM-11", "IM-13", "IM-14")))
    required.append(CostLine(
        "cos", "Certificate of Sponsorship", money(COS_FEE), "Sponsor (employer)",
        sponsor_note, get_immigration_sources("IM-05", "IM-12")))
    isc = isc_amount(months, inputs.sponsor_size)
    first, extra = isc_periods(months)
    if inputs.sponsor_size == SPONSOR_LARGE:
        isc_note = f"£{ISC_LARGE_FIRST:,.0f} for up to 12 months plus £{ISC_LARGE_EXTRA:,.0f} for each further 6 months."
    else:
        isc_note = f"£{ISC_SMALL_FIRST:,.0f} for up to 12 months plus £{ISC_SMALL_EXTRA:,.0f} for each further 6 months."
    if not first:
        isc_note = "Not payable for an assignment of under 6 months applied for from outside the UK."
    elif extra:
        isc_note += " A part period is charged as a full period (our assumption)."
    required.append(CostLine(
        "isc", "Immigration Skills Charge", isc, "Sponsor (employer)",
        isc_note + " " + sponsor_note, get_immigration_sources("IM-06", "IM-12")))

    licence = SPONSOR_LICENCE_LARGE if inputs.sponsor_size == SPONSOR_LARGE else SPONSOR_LICENCE_SMALL
    optional = [
        CostLine("sponsor_licence", "Sponsor licence (one-off, only if the UK business has none)",
                 money(licence), "Sponsor (employer)",
                 "A one-off cost to the UK business, not a cost of this assignment. Not counted in the total.",
                 get_immigration_sources("IM-05")),
        CostLine("priority", "Priority service (optional)", money(PRIORITY_FEE),
                 "Employer or employee, as company policy decides",
                 "Paid on top of the application fee. A decision is usually within 5 working days. "
                 "Whether it is open for this route is shown on GOV.UK when applying.",
                 get_immigration_sources("IM-08", "IM-13")),
        CostLine("super_priority", "Super priority service (optional)", money(SUPER_PRIORITY_FEE),
                 "Employer or employee, as company policy decides",
                 "Paid on top of the application fee. A decision is usually by the end of the next working day "
                 "after identity is proved. Eligibility is not confirmed.",
                 get_immigration_sources("IM-08", "IM-13")),
    ]
    return tuple(required), tuple(optional)


def _timeline(inputs: ImmigrationInputs, today: date):
    start = inputs.start_date
    earliest = add_months(start, -APPLY_EARLIEST_MONTHS)
    latest = start - timedelta(days=USUAL_DECISION_DAYS + PLANNING_BUFFER_DAYS)
    permission_end = inputs.end_date + timedelta(days=PERMISSION_EXTRA_DAYS)
    steps = (
        TimelineStep("Sponsor holds a licence and assigns the Certificate of Sponsorship", None,
                     "Before the employee can apply. The employer arranges this.",
                     get_immigration_sources("IM-05", "IM-12")),
        TimelineStep("Earliest date to apply", earliest,
                     "An application can be made up to 3 months before the start date.",
                     get_immigration_sources("IM-01")),
        TimelineStep("Latest sensible date to apply", latest,
                     "The start date less the usual 3-week decision time and a 2-week buffer. "
                     "The buffer is our planning assumption, not a rule.",
                     get_immigration_sources("IM-01", "IM-09")),
        TimelineStep("Assignment start and right-to-work check", start,
                     "The employer checks the employee's right to work before they start, using an online share code.",
                     get_immigration_sources("VI-06")),
        TimelineStep("Assignment end", inputs.end_date,
                     "Last day of the planned assignment.", ()),
        TimelineStep("Latest end of permission to stay (certificate period plus 14 days)", permission_end,
                     "Permission is for the certificate period plus 14 days, or 5 years, whichever is shorter.",
                     get_immigration_sources("IM-13")),
    )
    illustrative = start <= today or earliest <= today
    return steps, illustrative


def _visits() -> tuple:
    return (
        Check("eta", "Business trips before the assignment starts", INFO,
              f"A Swiss citizen needs an Electronic Travel Authorisation (ETA, £{ETA_FEE:,.0f}) to visit the UK "
              "without a visa. It allows a business trip such as meetings, for up to 6 months, but it does not "
              "allow work.",
              get_immigration_sources("VI-01", "VI-03")),
        Check("standard_visitor", "Standard Visitor visa", INFO,
              f"Where a visa is needed (£{STANDARD_VISITOR_FEE:,.0f}) it allows business activities such as meetings, "
              "usually for up to 6 months. Paid or unpaid work for a UK company is not allowed. A Swiss citizen "
              "uses the ETA instead.",
              get_immigration_sources("VI-02", "VI-04")),
        Check("work_not_visit", "Working in the UK", INFO,
              "The 2-year assignment is work, so it needs the Senior or Specialist Worker visa. An ETA or a "
              "visitor visa is not enough, and visits cannot be used to start work early.",
              get_immigration_sources("VI-03", "IM-01")),
        Check("visit_tax", "Short business visits and tax", INFO,
              "Short business visits can still raise PAYE, income tax and National Insurance questions. "
              "HMRC explains when in its guidance for overseas workers on short visits.",
              get_immigration_sources("VI-05")),
    )


def _employer_duties() -> tuple:
    return (
        Check("right_to_work", "Right-to-work check", INFO,
              "The employer must check the right to work before the employee starts. A worker on a work visa "
              "proves it with an online share code. The employer should read the Home Office guide for the "
              "steps and the consequences of getting it wrong.",
              get_immigration_sources("VI-06")),
        Check("sponsor_duties", "Sponsor duties", INFO,
              "The sponsor must pay the Immigration Skills Charge and must not recover it, or other costs "
              "linked to the sponsorship, from the worker.",
              get_immigration_sources("IM-12")),
        Check("isc_tax", "Tax on employer-paid sponsorship fees", INFO,
              "HMRC has published a new income tax exemption for employer-paid sponsorship fees for people "
              "sponsored under the Skilled Worker route. It does not name this route, so the cost estimate "
              "does not assume it applies.",
              get_immigration_sources("IM-07")),
    )


# ---------------------------------------------------------------- entry point

def assess(inputs: ImmigrationInputs) -> ImmigrationAssessment:
    """Build the full immigration assessment."""
    months = _validate(inputs)
    today = inputs.today or date.today()

    checks = _checks(inputs, months)
    required, optional = _costs(inputs, months)
    timeline, illustrative = _timeline(inputs, today)

    required_total = sum((line.amount for line in required), money(0))
    employer_only = sum((line.amount for line in required if line.key in ("cos", "isc")), money(0))
    policy_dependent = required_total - employer_only
    selected = {
        PRIORITY_NONE: money(0),
        PRIORITY_STANDARD: money(PRIORITY_FEE),
        PRIORITY_SUPER: money(SUPER_PRIORITY_FEE),
    }[inputs.priority]

    warnings = []
    if illustrative:
        warnings.append(
            "The dates are in the past or too close to apply in time, so the timeline is illustrative. "
            "It shows how the steps would line up, not a plan that can still be followed."
        )
    if ihs_years(months) != ihs_years_certificate_only(months):
        warnings.append(
            "The Immigration Health Surcharge is worked out on the visa length, which is the certificate "
            "period plus 14 days. For this assignment the extra 14 days add half a year or more to the "
            "charge. Check the official calculator before paying."
        )
    for check in checks:
        if check.status == NOT_MET:
            warnings.append(f"{check.label}: {check.detail}")

    assumptions = (
        "Swiss national, applying from outside the UK, on the Senior or Specialist Worker route.",
        "Fees are those on GOV.UK on the retrieval dates in the register and can change.",
        "A started 6-month period is charged in full for the Immigration Skills Charge.",
        "Immigration costs are shown here and are not part of the cost table on the first tab.",
        "This is an indicative check. The Home Office decides eligibility.",
    )
    source_ids = ["IM-01", "IM-02", "IM-03", "IM-04", "IM-05", "IM-06", "IM-07", "IM-08", "IM-09",
                  "IM-11", "IM-12", "IM-13", "IM-14", "VI-01", "VI-02", "VI-03", "VI-04", "VI-05", "VI-06"]
    return ImmigrationAssessment(
        inputs=inputs, months=months, route="Senior or Specialist Worker (Global Business Mobility)",
        checks=checks, required_costs=required, optional_costs=optional,
        required_total=required_total, employer_only_total=employer_only,
        policy_dependent_total=policy_dependent, selected_options_total=selected,
        total_with_selected_options=required_total + selected,
        timeline=timeline, timeline_is_illustrative=illustrative,
        visits=_visits(), employer_duties=_employer_duties(),
        warnings=tuple(warnings), assumptions=assumptions,
        sources=tuple(get_immigration_sources(*source_ids)),
    )
