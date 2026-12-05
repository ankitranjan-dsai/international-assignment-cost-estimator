"""Social security: which country's system applies, and the contributions.

Primary scenario (decision D-04, register SS-01, SS-03 to SS-05): the employee
stays in the Swiss system under a PDA1 certificate of coverage, because they are
sent from Switzerland to the UK by their Swiss employer for up to 2 years. No UK
National Insurance (Class 1 or Class 1A) is then due.

Why 24 months qualifies: Article 14(1) of the UK-Switzerland Convention keeps a
detached worker in the sending State's system when "the anticipated duration of
such work does not exceed 24 months" and the worker is not sent to replace another
detached worker. "Does not exceed" includes exactly 24 months. The cover still
depends on the Swiss institution issuing the certificate (Annex 1, Article 17(2)),
on the employer ordinarily doing substantial business in Switzerland, and on the
worker having been in the Swiss system beforehand (at least one month, as an
indication, per the Joint Administrative Committee). An extension beyond 24 months
would need an agreed exception under Article 17.

Fallback scenario: if no certificate is issued, UK National Insurance would
apply instead. The fallback is indicative only, see the notes on each rate.

Swiss rates for 2026 (SW-01, SW-02, SW-04):
- AHV 4.35% + IV 0.70% + EO 0.25% = 5.3% each for employee and employer, on the
  whole wage with no ceiling.
- ALV 1.1% each, only on the part of the wage up to CHF 148,200.
- BVG (second pillar) is outside the scope of this estimate.
"""

from dataclasses import dataclass
from decimal import Decimal

from .currency import money, to_decimal

SCENARIO_PDA1 = "swiss_pda1"
SCENARIO_UK_NIC = "uk_national_insurance"
SCENARIO_CHOICES = [
    (SCENARIO_PDA1, "Swiss social security continues (PDA1 certificate of coverage)"),
    (SCENARIO_UK_NIC, "UK National Insurance applies (indicative fallback)"),
]

AHV_IV_EO_RATE = Decimal("0.053")  # per side
ALV_RATE = Decimal("0.011")  # per side
ALV_CEILING = Decimal("148200")

UK_SECONDARY_THRESHOLD = Decimal("5000")
UK_EMPLOYER_RATE = Decimal("0.15")
UK_CLASS_1A_RATE = Decimal("0.15")
ZERO = Decimal("0")


@dataclass(frozen=True)
class SwissSocialSecurity:
    insured_wage: Decimal
    ahv_iv_eo_employee: Decimal
    alv_employee: Decimal
    ahv_iv_eo_employer: Decimal
    alv_employer: Decimal

    @property
    def employee_total(self) -> Decimal:
        return self.ahv_iv_eo_employee + self.alv_employee

    @property
    def employer_total(self) -> Decimal:
        return self.ahv_iv_eo_employer + self.alv_employer


def swiss_social_security(insured_wage_chf) -> SwissSocialSecurity:
    """AHV/IV/EO and ALV on salary plus bonus, for each side (CHF)."""
    wage = to_decimal(insured_wage_chf)
    if wage < 0:
        raise ValueError("Wages cannot be negative.")
    ahv = money(wage * AHV_IV_EO_RATE)
    alv = money(min(wage, ALV_CEILING) * ALV_RATE)
    return SwissSocialSecurity(
        insured_wage=wage,
        ahv_iv_eo_employee=ahv,
        alv_employee=alv,
        ahv_iv_eo_employer=ahv,
        alv_employer=alv,
    )


def uk_employer_class_1(class_1_earnings) -> Decimal:
    """Employer Class 1 on earnings above the annual secondary threshold (unrounded)."""
    earnings = to_decimal(class_1_earnings)
    return max(ZERO, earnings - UK_SECONDARY_THRESHOLD) * UK_EMPLOYER_RATE


def uk_class_1a(benefits_total) -> Decimal:
    """Employer Class 1A on taxable benefits that are not Class 1 earnings (unrounded)."""
    return max(ZERO, to_decimal(benefits_total)) * UK_CLASS_1A_RATE


JUSTIFICATION = {
    SCENARIO_PDA1: (
        "A Swiss employer sends the employee to its UK subsidiary for a posting expected to last "
        "no more than 24 months. Under Article 14(1) of the UK-Switzerland social security "
        "Convention the employee then stays in the Swiss system, so there is no UK National "
        "Insurance, if the Swiss institution issues the PDA1 certificate. 'Does not exceed 24 "
        "months' includes exactly 24 months, but the cover ends at 24 months unless both countries "
        "agree an exception, and it depends on the conditions in the sources being met (Swiss "
        "employer with substantial Swiss activity, cover in Switzerland before the posting, not "
        "replacing another detached worker). The employer remains liable for the Swiss contributions."
    ),
    SCENARIO_UK_NIC: (
        "Used if no PDA1 is issued. UK employer Class 1 National Insurance (15% above the GBP 5,000 "
        "threshold) is applied to salary, bonus, the cash allowance and the rent, and Class 1A "
        "(15%) to taxable relocation benefits. The employer-paid income tax is left out of the "
        "National Insurance base, which has not been verified against an HMRC source. Swiss "
        "employer contributions are set to zero. Treat the figure as indicative."
    ),
}
