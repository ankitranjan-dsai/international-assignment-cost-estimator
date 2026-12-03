"""The mandatory reference case: a Swiss employee sent from Zurich to London.

The form opens on these values, the Load button restores them, and the tests and
the independent check use them, so there is one definition of the case.
"""

from datetime import date
from decimal import Decimal

from .cost_estimator import AssignmentInputs

REFERENCE_VALUES = {
    "home_country": "CH",
    "home_city": "zurich",
    "host_country": "GB",
    "host_city": "london",
    "nationality": "CH",
    "marital_status": "single",
    "children": 0,
    "months_with_employer": 36,
    "start_date": date(2026, 4, 6),
    "end_date": date(2028, 4, 5),
    "salary_chf": Decimal("150000"),
    "bonus_chf": Decimal("20000"),
    "monthly_housing_gbp": Decimal("3000"),
    "cash_allowance_chf": Decimal("5000"),
    "moving_gbp": Decimal("6000"),
    "temporary_accommodation_gbp": Decimal("4000"),
    "fx_rate": Decimal("1.10"),
    "scenario": "swiss_pda1",
    "cash_treatment": "taxable",
    "moving_treatment": "qualifying",
    "temporary_treatment": "qualifying",
    "sponsor_size": "large",
    "priority": "none",
}


def reference_inputs() -> AssignmentInputs:
    values = REFERENCE_VALUES
    return AssignmentInputs(
        salary_chf=values["salary_chf"],
        bonus_chf=values["bonus_chf"],
        monthly_housing_gbp=values["monthly_housing_gbp"],
        cash_allowance_chf=values["cash_allowance_chf"],
        moving_gbp=values["moving_gbp"],
        temporary_accommodation_gbp=values["temporary_accommodation_gbp"],
        fx_rate=values["fx_rate"],
        scenario=values["scenario"],
        cash_treatment=values["cash_treatment"],
        moving_treatment=values["moving_treatment"],
        temporary_treatment=values["temporary_treatment"],
        start_date=values["start_date"],
        end_date=values["end_date"],
    )


def reference_form_data() -> dict:
    """The reference case as the strings a browser would submit, for the Load button."""
    data = {}
    for key, value in REFERENCE_VALUES.items():
        data[key] = value.isoformat() if isinstance(value, date) else str(value)
    return data
