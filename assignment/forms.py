"""Input forms for the two tabs.

The form accepts only what the estimator supports: a Swiss national, single, no
children, Zurich to London, for the period 6 April 2026 to 5 April 2028. Anything
else gets a plain explanation rather than a wrong answer.
"""

import re
from decimal import Decimal, InvalidOperation

from django import forms

from .services import benefits as ben
from .services import social_security as ss
from .services.cost_estimator import AssignmentInputs, SUPPORTED_END, SUPPORTED_START
from .services.currency import MAX_RATE, MIN_RATE
from .services.immigration import (
    PRIORITY_CHOICES,
    PRIORITY_NONE,
    SPONSOR_CHOICES,
    SPONSOR_LARGE,
    ImmigrationInputs,
)
from .services.swiss_tax import SUPPORTED_MAX_CHF, SUPPORTED_MIN_CHF

DATE_INPUT = forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
SUPPORTED_PERIOD_TEXT = "6 April 2026 to 5 April 2028 (UK tax years 2026/27 and 2027/28)"


class MoneyField(forms.DecimalField):
    """A decimal field that tolerates thousands separators, spaces and currency marks."""

    def to_python(self, value):
        if isinstance(value, str):
            cleaned = re.sub(r"(?i)\bchf\b|\bgbp\b|£|,|\s|'", "", value)
            if cleaned == "":
                return super().to_python("")
            try:
                Decimal(cleaned)
            except InvalidOperation:
                raise forms.ValidationError("Enter a number, for example 150000 or 150,000.", code="invalid")
            value = cleaned
        return super().to_python(value)


def _fixed_choice(label, value, text, help_text=""):
    return forms.ChoiceField(
        label=label, choices=[(value, text)], initial=value, help_text=help_text,
        error_messages={"invalid_choice": f"Only {text} is supported in this version."},
    )


def _amount(label, help_text="", max_digits=12):
    return MoneyField(
        label=label, help_text=help_text, min_value=Decimal("0"), max_digits=max_digits,
        decimal_places=2,
        error_messages={
            "required": "Enter an amount. Use 0 if there is none.",
            "invalid": "Enter a number, for example 150000 or 150,000.",
            "min_value": "The amount cannot be negative.",
            "max_digits": "That number is too large.",
            "max_decimal_places": "Use at most two decimal places.",
            "max_whole_digits": "That number is too large.",
        },
    )


def _date(label, help_text=""):
    return forms.DateField(
        label=label, help_text=help_text, widget=DATE_INPUT, input_formats=["%Y-%m-%d", "%d/%m/%Y"],
        error_messages={"required": "Enter a date.", "invalid": "Enter a date, for example 2026-04-06."},
    )


class AssignmentForm(forms.Form):
    # Who and where. Fixed to the supported case.
    home_country = _fixed_choice("Home country", "CH", "Switzerland")
    home_city = _fixed_choice("Home city", "zurich", "Zurich")
    host_country = _fixed_choice("Host country", "GB", "United Kingdom")
    host_city = _fixed_choice("Host city", "london", "London")
    nationality = _fixed_choice("Nationality", "CH", "Swiss")
    marital_status = _fixed_choice("Marital status", "single", "Single")
    children = _fixed_choice("Children", "0", "None")
    months_with_employer = forms.IntegerField(
        label="Months with the employer", min_value=0, max_value=600,
        error_messages={"required": "Enter the number of months.",
                        "invalid": "Enter a whole number of months.",
                        "min_value": "Months cannot be negative.", "max_value": "Enter a realistic number of months."},
    )
    start_date = _date("Assignment start", "Supported: 6 April 2026.")
    end_date = _date("Assignment end", "Supported: 5 April 2028.")

    # Home pay (Swiss francs, per year).
    salary_chf = _amount("Annual base salary (CHF)")
    bonus_chf = _amount("Annual bonus (CHF)", "Assumed to be paid in each year.")

    # Assignment benefits.
    monthly_housing_gbp = _amount(
        "Housing paid to the landlord (GBP per month)",
        "Paid directly to the landlord. Recurs in both years.")
    cash_allowance_chf = _amount("Cash relocation allowance (CHF, Year 1 only)")
    moving_gbp = _amount("Moving costs (GBP, Year 1 only)")
    temporary_accommodation_gbp = _amount("Temporary accommodation (GBP, Year 1 only)",
                                          "For example the first 4 weeks.")

    fx_rate = MoneyField(
        label="Exchange rate (CHF per GBP 1)", max_digits=8, decimal_places=6,
        help_text="CHF amounts are divided by this rate.",
        error_messages={"required": "Enter an exchange rate.", "invalid": "Enter a number, for example 1.10.",
                        "max_digits": "That number is too large.", "max_decimal_places": "Use at most six decimal places.",
                        "max_whole_digits": "That number is too large."},
    )

    # Treatment choices.
    scenario = forms.ChoiceField(
        label="Social security that applies",
        choices=[(ss.SCENARIO_PDA1, "Swiss social security continues (PDA1 certificate)"),
                 (ss.SCENARIO_UK_NIC, "UK National Insurance applies (indicative fallback)")],
        initial=ss.SCENARIO_PDA1, widget=forms.RadioSelect,
    )
    cash_treatment = forms.ChoiceField(
        label="Cash relocation allowance",
        choices=[(ben.TREAT_TAXABLE, "Taxable cash (default)"),
                 (ben.TREAT_QUALIFYING, "Counts towards the £8,000 relocation limit")],
        initial=ben.TREAT_TAXABLE)
    moving_treatment = forms.ChoiceField(
        label="Moving costs",
        choices=[(ben.TREAT_QUALIFYING, "Counts towards the £8,000 relocation limit (default)"),
                 (ben.TREAT_TAXABLE, "Fully taxable")],
        initial=ben.TREAT_QUALIFYING)
    temporary_treatment = forms.ChoiceField(
        label="Temporary accommodation",
        choices=[(ben.TREAT_QUALIFYING, "Counts towards the £8,000 relocation limit (default)"),
                 (ben.TREAT_TAXABLE, "Fully taxable")],
        initial=ben.TREAT_QUALIFYING)

    def clean_fx_rate(self):
        rate = self.cleaned_data["fx_rate"]
        if not (Decimal(str(MIN_RATE)) <= rate <= Decimal(str(MAX_RATE))):
            raise forms.ValidationError(
                f"Enter a rate between {MIN_RATE} and {MAX_RATE} Swiss francs per pound.")
        return rate

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end:
            if end <= start:
                self.add_error("end_date", "The end date must be after the start date.")
            elif start != SUPPORTED_START or end != SUPPORTED_END:
                self.add_error(
                    "start_date",
                    f"This version covers one period only: {SUPPORTED_PERIOD_TEXT}.")
        salary, bonus = cleaned.get("salary_chf"), cleaned.get("bonus_chf")
        if salary is not None and bonus is not None:
            total = salary + bonus
            if not (SUPPORTED_MIN_CHF <= total <= SUPPORTED_MAX_CHF):
                self.add_error(
                    "salary_chf",
                    "The hypothetical Swiss tax is only estimated for salary plus bonus between "
                    f"CHF {SUPPORTED_MIN_CHF:,.0f} and CHF {SUPPORTED_MAX_CHF:,.0f} a year.")
        return cleaned

    def to_inputs(self) -> AssignmentInputs:
        data = self.cleaned_data
        return AssignmentInputs(
            salary_chf=data["salary_chf"], bonus_chf=data["bonus_chf"],
            monthly_housing_gbp=data["monthly_housing_gbp"],
            cash_allowance_chf=data["cash_allowance_chf"], moving_gbp=data["moving_gbp"],
            temporary_accommodation_gbp=data["temporary_accommodation_gbp"],
            fx_rate=data["fx_rate"], scenario=data["scenario"],
            cash_treatment=data["cash_treatment"], moving_treatment=data["moving_treatment"],
            temporary_treatment=data["temporary_treatment"],
            start_date=data["start_date"], end_date=data["end_date"],
        )


class ImmigrationForm(forms.Form):
    nationality = _fixed_choice("Nationality", "CH", "Swiss")
    home_country = _fixed_choice("Country the employee is sent from", "CH", "Switzerland")
    host_country = _fixed_choice("Destination country", "GB", "United Kingdom")
    months_with_employer = forms.IntegerField(
        label="Months with the employer", min_value=0, max_value=600,
        error_messages={"required": "Enter the number of months.",
                        "invalid": "Enter a whole number of months.",
                        "min_value": "Months cannot be negative.", "max_value": "Enter a realistic number of months."},
    )
    start_date = _date("Assignment start", "Supported: 6 April 2026.")
    end_date = _date("Assignment end", "Supported: 5 April 2028.")
    salary_chf = _amount("Annual base salary (CHF)", "Used for the salary threshold.")
    fx_rate = MoneyField(
        label="Exchange rate (CHF per GBP 1)", max_digits=8, decimal_places=6,
        error_messages={"required": "Enter an exchange rate.", "invalid": "Enter a number, for example 1.10.",
                        "max_digits": "That number is too large.", "max_decimal_places": "Use at most six decimal places.",
                        "max_whole_digits": "That number is too large."},
    )
    sponsor_size = forms.ChoiceField(
        label="UK sponsor size",
        choices=[(SPONSOR_LARGE, "Large or medium sponsor"), ("small", "Small or charitable sponsor")],
        initial=SPONSOR_LARGE)
    priority = forms.ChoiceField(
        label="Faster decision (optional)",
        choices=[(PRIORITY_NONE, "None"), ("priority", "Priority service (£500)"),
                 ("super_priority", "Super priority service (£1,000)")],
        initial=PRIORITY_NONE)

    def clean_fx_rate(self):
        rate = self.cleaned_data["fx_rate"]
        if not (Decimal(str(MIN_RATE)) <= rate <= Decimal(str(MAX_RATE))):
            raise forms.ValidationError(
                f"Enter a rate between {MIN_RATE} and {MAX_RATE} Swiss francs per pound.")
        return rate

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_date"), cleaned.get("end_date")
        if start and end:
            if end <= start:
                self.add_error("end_date", "The end date must be after the start date.")
            elif start != SUPPORTED_START or end != SUPPORTED_END:
                self.add_error(
                    "start_date",
                    f"This version covers one period only: {SUPPORTED_PERIOD_TEXT}.")
        return cleaned

    def to_inputs(self) -> ImmigrationInputs:
        from .services.currency import chf_to_gbp

        data = self.cleaned_data
        return ImmigrationInputs(
            annual_salary_gbp=chf_to_gbp(data["salary_chf"], data["fx_rate"]),
            months_with_employer=data["months_with_employer"],
            start_date=data["start_date"], end_date=data["end_date"],
            nationality=data["nationality"], sponsor_size=data["sponsor_size"],
            priority=data["priority"],
        )
