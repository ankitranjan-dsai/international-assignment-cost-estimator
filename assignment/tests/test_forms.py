"""Form parsing and validation, including awkward and hostile input."""

from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from assignment.forms import AssignmentForm, ImmigrationForm
from assignment.services.reference_case import reference_form_data

D = Decimal


def cost_form(**overrides):
    data = reference_form_data()
    data.update(overrides)
    return AssignmentForm(data)


def immigration_form(**overrides):
    data = reference_form_data()
    data.update(overrides)
    return ImmigrationForm(data)


class CostFormTests(SimpleTestCase):
    def test_reference_case_is_valid(self):
        form = cost_form()
        self.assertTrue(form.is_valid(), form.errors)
        inputs = form.to_inputs()
        self.assertEqual(inputs.salary_chf, D("150000"))
        self.assertEqual(inputs.fx_rate, D("1.10"))
        self.assertEqual(inputs.start_date, date(2026, 4, 6))

    def test_thousand_separators_currency_symbols_and_spaces_are_accepted(self):
        for text in ("150,000", "150 000", "CHF 150,000", "150'000", " 150000 "):
            with self.subTest(text=text):
                form = cost_form(salary_chf=text)
                self.assertTrue(form.is_valid(), form.errors)
                self.assertEqual(form.cleaned_data["salary_chf"], D("150000"))

    def test_pound_sign_is_accepted_for_gbp_fields(self):
        form = cost_form(monthly_housing_gbp="£3,000")
        self.assertTrue(form.is_valid(), form.errors)

    def test_text_and_non_finite_numbers_are_rejected_with_a_message(self):
        for bad in ("abc", "NaN", "Infinity", "-Infinity", "1e999", "12..5"):
            with self.subTest(bad=bad):
                form = cost_form(salary_chf=bad)
                self.assertFalse(form.is_valid())
                self.assertIn("salary_chf", form.errors)

    def test_blank_required_fields_are_rejected(self):
        for field in ("salary_chf", "bonus_chf", "fx_rate", "monthly_housing_gbp", "start_date"):
            with self.subTest(field=field):
                form = cost_form(**{field: ""})
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)

    def test_negative_amounts_are_rejected(self):
        for field in ("salary_chf", "bonus_chf", "monthly_housing_gbp", "moving_gbp"):
            with self.subTest(field=field):
                self.assertIn(field, cost_form(**{field: "-1"}).errors)

    def test_unusable_exchange_rates_are_rejected(self):
        for bad in ("0", "-1.1", "0.2", "5", "abc", ""):
            with self.subTest(rate=bad):
                self.assertIn("fx_rate", cost_form(fx_rate=bad).errors)

    def test_exchange_rate_is_editable_inside_the_range(self):
        form = cost_form(fx_rate="1.2345")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.to_inputs().fx_rate, D("1.2345"))

    def test_unsupported_countries_cities_and_circumstances_are_rejected(self):
        for field, value in (
            ("home_country", "DE"), ("host_country", "FR"), ("home_city", "geneva"),
            ("host_city", "leeds"), ("nationality", "DE"), ("marital_status", "married"),
            ("children", "2"),
        ):
            with self.subTest(field=field):
                form = cost_form(**{field: value})
                self.assertFalse(form.is_valid())
                self.assertIn("Only", form.errors[field][0])

    def test_unsupported_dates_are_rejected(self):
        form = cost_form(start_date="2027-04-06", end_date="2029-04-05")
        self.assertFalse(form.is_valid())
        self.assertTrue(form.errors)

    def test_end_before_start_is_rejected(self):
        self.assertFalse(cost_form(start_date="2028-04-05", end_date="2026-04-06").is_valid())

    def test_garbage_dates_are_rejected(self):
        self.assertIn("start_date", cost_form(start_date="not a date").errors)

    def test_salary_plus_bonus_outside_the_supported_range_is_rejected(self):
        for salary, bonus in (("20000", "0"), ("600000", "0"), ("30000", "10000")):
            with self.subTest(salary=salary):
                form = cost_form(salary_chf=salary, bonus_chf=bonus)
                self.assertFalse(form.is_valid())
                self.assertTrue(form.non_field_errors() or form.errors)

    def test_range_edges_are_accepted(self):
        self.assertTrue(cost_form(salary_chf="50000", bonus_chf="0").is_valid())
        self.assertTrue(cost_form(salary_chf="500000", bonus_chf="0").is_valid())

    def test_unknown_choices_are_rejected(self):
        for field in ("scenario", "cash_treatment", "moving_treatment", "temporary_treatment"):
            with self.subTest(field=field):
                self.assertIn(field, cost_form(**{field: "nonsense"}).errors)

    def test_very_long_numbers_are_rejected_not_crashed(self):
        self.assertIn("salary_chf", cost_form(salary_chf="9" * 40).errors)

    def test_months_with_employer_must_be_a_sensible_whole_number(self):
        for bad in ("-1", "abc", "1.5", "", "9999"):
            with self.subTest(bad=bad):
                self.assertIn("months_with_employer", cost_form(months_with_employer=bad).errors)


class ImmigrationFormTests(SimpleTestCase):
    def test_reference_case_is_valid_and_converts_salary_to_pounds(self):
        form = immigration_form()
        self.assertTrue(form.is_valid(), form.errors)
        inputs = form.to_inputs()
        self.assertEqual(inputs.annual_salary_gbp, D("136363.64"))
        self.assertEqual(inputs.months_with_employer, 36)

    def test_only_swiss_nationals_and_the_supported_countries(self):
        for field, value in (("nationality", "FR"), ("home_country", "DE"), ("host_country", "US")):
            with self.subTest(field=field):
                self.assertIn(field, immigration_form(**{field: value}).errors)

    def test_bad_choices_and_numbers_are_rejected(self):
        self.assertIn("sponsor_size", immigration_form(sponsor_size="x").errors)
        self.assertIn("priority", immigration_form(priority="x").errors)
        self.assertIn("salary_chf", immigration_form(salary_chf="abc").errors)
        self.assertIn("fx_rate", immigration_form(fx_rate="0").errors)
        self.assertIn("months_with_employer", immigration_form(months_with_employer="-3").errors)
