"""Assignment benefits and their UK tax classification.

Rules used (register RL-01 to RL-07):
- Qualifying relocation costs are exempt up to GBP 8,000 in total. The limit is
  aggregate: moving and temporary accommodation share it, they do not each get
  GBP 8,000 (RL-01).
- Temporary accommodation for the first weeks after arrival can qualify. Housing
  the employee will occupy for the whole posting does not (RL-03).
- A flat-rate cash allowance is strictly taxable through payroll; HMRC may
  accept it as qualifying only if it is reasonable and meets the listed
  conditions. The default here is taxable (RL-04).
- Rent paid to the landlord on the employee's behalf is the employee's own bill,
  so it is taxed as earnings under section 62 and is never exempt (RL-05).

The excess over GBP 8,000 is shared between the qualifying items in proportion
to their size, with the last item taking the rounding remainder so the parts add
up exactly.
"""

from dataclasses import dataclass
from decimal import Decimal

from .currency import money, to_decimal

RELOCATION_EXEMPT_LIMIT = Decimal("8000")

TREAT_TAXABLE = "taxable"
TREAT_QUALIFYING = "qualifying"

NIC_CLASS_1 = "class1"
NIC_CLASS_1A = "class1a"
NIC_NONE = "none"

TAX_TAXABLE = "taxable"
TAX_EXEMPT = "exempt"
TAX_PART = "part"

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class BenefitLine:
    key: str
    label: str
    amount: Decimal
    taxable: Decimal
    exempt: Decimal
    tax_class: str  # taxable / exempt / part (drives the badge colour)
    classification: str  # text shown on the page
    nic: str  # NIC treatment used by the fallback scenario only
    note: str
    sources: tuple


def _classify_relocation(amount: Decimal, taxable: Decimal, exempt: Decimal, forced_taxable: bool):
    if amount == 0:
        return TAX_EXEMPT, "No amount in this year"
    if forced_taxable:
        return TAX_TAXABLE, "Taxable (treated as not qualifying)"
    if taxable == 0:
        return TAX_EXEMPT, "Exempt (qualifying relocation, within the GBP 8,000 limit)"
    if exempt == 0:
        return TAX_TAXABLE, "Taxable (whole amount above the GBP 8,000 limit)"
    return TAX_PART, f"Part exempt (GBP {exempt:,.2f} exempt, GBP {taxable:,.2f} taxable)"


def build_benefits(
    *,
    annual_housing_gbp,
    cash_allowance_gbp,
    moving_gbp,
    temporary_accommodation_gbp,
    cash_treatment=TREAT_TAXABLE,
    moving_treatment=TREAT_QUALIFYING,
    temporary_treatment=TREAT_QUALIFYING,
):
    """Return the benefit lines for one assignment year.

    For Year 2 the caller passes zero for the three one-off items.
    """
    housing = money(annual_housing_gbp)
    cash = money(cash_allowance_gbp)
    moving = money(moving_gbp)
    temporary = money(temporary_accommodation_gbp)

    # Items that count towards the single GBP 8,000 limit, in display order.
    pool = []
    if cash_treatment == TREAT_QUALIFYING:
        pool.append(("cash", cash))
    if moving_treatment == TREAT_QUALIFYING:
        pool.append(("moving", moving))
    if temporary_treatment == TREAT_QUALIFYING:
        pool.append(("temporary", temporary))

    pool_total = sum((amount for _, amount in pool), ZERO)
    exempt_total = min(pool_total, RELOCATION_EXEMPT_LIMIT)
    excess = pool_total - exempt_total

    taxable_by_item = {}
    running = ZERO
    live = [(key, amount) for key, amount in pool if amount > 0]
    for index, (key, amount) in enumerate(live):
        if index == len(live) - 1:
            share = excess - running
        else:
            share = money(excess * amount / pool_total)
            running += share
        taxable_by_item[key] = share

    def relocation_line(key, label, amount, treatment, nic_when_taxable, note, sources):
        forced = treatment == TREAT_TAXABLE
        taxable = amount if forced else taxable_by_item.get(key, ZERO)
        exempt = amount - taxable
        tax_class, text = _classify_relocation(amount, taxable, exempt, forced)
        return BenefitLine(
            key=key, label=label, amount=amount, taxable=taxable, exempt=exempt,
            tax_class=tax_class, classification=text, nic=nic_when_taxable,
            note=note, sources=sources,
        )

    housing_line = BenefitLine(
        key="housing",
        label="Housing paid directly to the landlord",
        amount=housing,
        taxable=housing,
        exempt=ZERO,
        tax_class=TAX_TAXABLE,
        classification="Taxable benefit (employer-paid rent, taxed as earnings)",
        nic=NIC_CLASS_1,
        note="The employer pays the employee's own rent, so it counts as earnings. It is never exempt.",
        sources=("RL-03", "RL-05"),
    )
    cash_line = relocation_line(
        "cash", "Cash relocation allowance", cash, cash_treatment, NIC_CLASS_1,
        "A flat-rate cash allowance goes through payroll as taxable pay unless HMRC accepts it as qualifying.",
        ("RL-01", "RL-04"),
    ) if cash_treatment == TREAT_QUALIFYING else BenefitLine(
        key="cash", label="Cash relocation allowance", amount=cash, taxable=cash, exempt=ZERO,
        tax_class=TAX_TAXABLE if cash else TAX_EXEMPT,
        classification="Taxable cash" if cash else "No amount in this year",
        nic=NIC_CLASS_1,
        note="A flat-rate cash allowance goes through payroll as taxable pay unless HMRC accepts it as qualifying.",
        sources=("RL-04",),
    )
    moving_line = relocation_line(
        "moving", "Moving costs", moving, moving_treatment, NIC_CLASS_1A,
        "Qualifying removal costs share the single GBP 8,000 exemption.", ("RL-01", "RL-02"),
    )
    temporary_line = relocation_line(
        "temporary", "Temporary accommodation (first 4 weeks)", temporary, temporary_treatment,
        NIC_CLASS_1A,
        "Short-stay accommodation while settling in can qualify. It shares the GBP 8,000 limit.",
        ("RL-01", "RL-03"),
    )
    return [housing_line, cash_line, moving_line, temporary_line]


def taxable_total(lines) -> Decimal:
    return sum((line.taxable for line in lines), ZERO)


def amount_total(lines) -> Decimal:
    return sum((line.amount for line in lines), ZERO)
