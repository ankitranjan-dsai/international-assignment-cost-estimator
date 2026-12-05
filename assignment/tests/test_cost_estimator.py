"""The two-year cost estimate: the mandatory case, edits to it, and its guard rails."""

import importlib.util
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.test import SimpleTestCase

from assignment.services import benefits as ben
from assignment.services import social_security as ss
from assignment.services.cost_estimator import (
    EstimateError, assignment_months, estimate, validate_dates,
)
from assignment.services.reference_case import reference_form_data, reference_inputs
from assignment.services.swiss_tax import SwissTaxError

D = Decimal
REPO = Path(__file__).resolve().parent.parent.parent


def section(result, key):
    return next(s for s in result.sections if s.key == key)


def line(result, section_key, line_key):
    return next(item for item in section(result, section_key).lines if item.key == line_key)


class MandatoryCaseTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.result = estimate(reference_inputs())

    def test_headline_figures(self):
        self.assertEqual(self.result.employer_cost, (D("280707.62"), D("260806.80"), D("541514.42")))

    def test_cost_multiples(self):
        self.assertEqual(self.result.cost_multiple, (D("1.8163"), D("1.6876"), D("1.7520")))

    def test_year_labels_use_no_platform_specific_date_flag(self):
        # Dates are written without strftime's "%-d", which raises on Windows.
        self.assertEqual(self.result.years[0].label, "Year 1 (6 Apr 2026 to 5 Apr 2027)")
        self.assertEqual(self.result.years[1].label, "Year 2 (6 Apr 2027 to 5 Apr 2028)")

    def test_home_pay(self):
        self.assertEqual(self.result.home_pay[:2], (D("154545.46"), D("154545.46")))
        self.assertEqual(self.result.home_pay[2], D("309090.92"))

    def test_four_sections_in_the_required_order(self):
        self.assertEqual(
            [s.title for s in self.result.sections],
            ["Home Pay", "Assignment Benefits", "Host Tax and Employer Charges", "Deductions"],
        )

    def test_housing_recurs_in_both_years_without_proration(self):
        housing = line(self.result, "benefits", "housing")
        self.assertEqual((housing.year1, housing.year2), (D("36000.00"), D("36000.00")))

    def test_one_off_items_appear_in_year_one_only(self):
        for key in ("cash", "moving", "temporary"):
            item = line(self.result, "benefits", key)
            self.assertGreater(item.year1, 0, key)
            self.assertEqual(item.year2, 0, key)

    def test_cash_allowance_converted_at_the_entered_rate(self):
        self.assertEqual(line(self.result, "benefits", "cash").year1, D("4545.45"))

    def test_relocation_classification_text(self):
        self.assertIn("Part exempt", line(self.result, "benefits", "moving").classification)
        self.assertEqual(line(self.result, "benefits", "moving").tax_class, ben.TAX_PART)

    def test_exemption_applied_once_across_both_items(self):
        # 10,000 of qualifying costs against a single 8,000 limit leaves 2,000 taxable.
        year1 = self.result.years[0]
        excess = sum(b.taxable for b in year1.benefits if b.key in ("moving", "temporary"))
        self.assertEqual(excess, D("2000.00"))

    def test_gross_up_is_a_converged_solution(self):
        for year in self.result.years:
            self.assertLess(year.gross_up.residual, D("0.000001"))
            self.assertGreater(year.gross_up.iterations, 1)
            self.assertGreater(year.tax_on_tax, 0)

    def test_initial_tax_and_tax_on_tax_are_reported_separately(self):
        initial = line(self.result, "host_tax", "uk_initial_tax")
        extra = line(self.result, "host_tax", "uk_tax_on_tax")
        self.assertEqual((initial.year1, extra.year1), (D("57512.74"), D("47055.88")))
        self.assertEqual((initial.year2, extra.year2), (D("54567.29"), D("44645.96")))

    def test_year_two_is_lower_because_one_off_items_drop_out(self):
        self.assertLess(self.result.employer_cost[1], self.result.employer_cost[0])

    def test_no_uk_national_insurance_under_pda1(self):
        keys = [item.key for item in section(self.result, "host_tax").lines]
        self.assertEqual(keys, ["uk_initial_tax", "uk_tax_on_tax", "swiss_employer_ss"])

    def test_formula_holds_line_by_line(self):
        for index, year in enumerate(self.result.years):
            column = ("year1", "year2")[index]
            parts = [getattr(section(self.result, key), column) for key in
                     ("home_pay", "benefits", "host_tax")]
            deductions = getattr(section(self.result, "deductions"), column)
            self.assertEqual(sum(parts) - deductions, self.result.employer_cost[index])

    def test_combined_is_the_sum_of_the_years(self):
        self.assertEqual(self.result.employer_cost[2], sum(self.result.employer_cost[:2]))
        for sec in self.result.sections:
            self.assertEqual(sec.combined, sec.year1 + sec.year2)

    def test_no_double_counting_of_swiss_social_security(self):
        # The employee share is a deduction once; the employer share is a charge once.
        self.assertEqual(
            line(self.result, "deductions", "hyp_ss").year1,
            line(self.result, "host_tax", "swiss_employer_ss").year1,
        )
        names = [item.label for sec in self.result.sections for item in sec.lines]
        self.assertEqual(len(names), len(set(names)))

    def test_deductions_use_the_swiss_calculation(self):
        self.assertEqual(line(self.result, "deductions", "hyp_ss").year1, D("9672.91"))

    def test_immigration_fees_are_not_in_the_cost_table(self):
        text = " ".join(item.label.lower() for sec in self.result.sections for item in sec.lines)
        for word in ("visa", "surcharge", "certificate of sponsorship", "skills charge"):
            self.assertNotIn(word, text)

    def test_24_month_boundary_is_flagged(self):
        self.assertTrue(any("24 months" in w for w in self.result.warnings))

    def test_swiss_cover_is_substantiated_by_the_convention(self):
        # Article 14(1): "does not exceed 24 months", so exactly 24 months is inside the limit.
        warning = next(w for w in self.result.warnings if "24 months" in w)
        self.assertIn("does not exceed 24 months", warning)
        self.assertNotIn("sits exactly on", warning)
        ids = {source.id for source in self.result.sources}
        self.assertTrue({"SS-01", "SS-03", "SS-04", "SS-05"} <= ids)
        self.assertIn("Article 14(1)", ss.JUSTIFICATION[ss.SCENARIO_PDA1])

    def test_sources_are_attached(self):
        self.assertGreater(len(self.result.sources), 10)
        for source in self.result.sources:
            self.assertTrue(source.url.startswith("https://"), source.id)

    def test_matches_the_independent_calculation(self):
        """scripts/independent_check.py re-derives the case in exact fractions."""
        spec = importlib.util.spec_from_file_location(
            "independent_check", REPO / "scripts" / "independent_check.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        year1, year2 = module.year(True), module.year(False)
        tolerance = float(module.TOLERANCE)
        self.assertAlmostEqual(float(self.result.employer_cost[0]), float(year1["cost"]), delta=tolerance)
        self.assertAlmostEqual(float(self.result.employer_cost[1]), float(year2["cost"]), delta=tolerance)

    def test_load_button_values_reproduce_the_case(self):
        data = reference_form_data()
        self.assertEqual(data["salary_chf"], "150000")
        self.assertEqual(data["fx_rate"], "1.10")


class EditedInputTests(SimpleTestCase):
    def setUp(self):
        self.base = reference_inputs()

    def test_every_value_is_editable_and_changes_the_answer(self):
        base = estimate(self.base).employer_cost[2]
        changes = {
            "salary_chf": D("160000"),
            "bonus_chf": D("30000"),
            "monthly_housing_gbp": D("3500"),
            "cash_allowance_chf": D("9000"),
            "moving_gbp": D("7000"),
            "temporary_accommodation_gbp": D("5000"),
            "fx_rate": D("1.20"),
        }
        for field, value in changes.items():
            with self.subTest(field=field):
                changed = estimate(replace(self.base, **{field: value})).employer_cost[2]
                self.assertNotEqual(changed, base)

    def test_swiss_tax_responds_to_salary_and_bonus(self):
        base = estimate(self.base)
        higher = estimate(replace(self.base, salary_chf=D("180000")))
        self.assertGreater(
            line(higher, "deductions", "hyp_federal").year1,
            line(base, "deductions", "hyp_federal").year1,
        )
        bonus = estimate(replace(self.base, bonus_chf=D("60000")))
        self.assertGreater(
            line(bonus, "deductions", "hyp_cantonal").year1,
            line(base, "deductions", "hyp_cantonal").year1,
        )

    def test_a_stronger_franc_lowers_the_pound_cost_of_home_pay(self):
        weaker = estimate(replace(self.base, fx_rate=D("1.00")))
        stronger = estimate(replace(self.base, fx_rate=D("1.25")))
        self.assertGreater(weaker.home_pay[0], stronger.home_pay[0])

    def test_no_benefits_still_calculates(self):
        result = estimate(replace(
            self.base, monthly_housing_gbp=D("0"), cash_allowance_chf=D("0"),
            moving_gbp=D("0"), temporary_accommodation_gbp=D("0")))
        self.assertGreater(result.employer_cost[0], 0)
        self.assertEqual(section(result, "benefits").year1, 0)

    def test_treatment_switches_change_the_tax(self):
        base = estimate(self.base)
        all_taxable = estimate(replace(
            self.base, moving_treatment=ben.TREAT_TAXABLE, temporary_treatment=ben.TREAT_TAXABLE))
        self.assertGreater(
            line(all_taxable, "host_tax", "uk_initial_tax").year1,
            line(base, "host_tax", "uk_initial_tax").year1,
        )

    def test_uk_national_insurance_fallback_adds_class_1_lines(self):
        result = estimate(replace(self.base, scenario=ss.SCENARIO_UK_NIC))
        keys = [item.key for item in section(result, "host_tax").lines]
        self.assertIn("uk_class_1", keys)
        self.assertIn("uk_class_1a", keys)
        self.assertNotIn("swiss_employer_ss", keys)
        self.assertTrue(any("indicative" in w.lower() for w in result.warnings))


class GuardRailTests(SimpleTestCase):
    def setUp(self):
        self.base = reference_inputs()

    def test_negative_amounts_are_refused(self):
        with self.assertRaises(EstimateError):
            estimate(replace(self.base, bonus_chf=D("-1")))

    def test_unusable_rates_are_refused(self):
        from assignment.services.currency import CurrencyError
        for rate in (D("0"), D("-1"), D("0.1"), D("9")):
            with self.subTest(rate=rate), self.assertRaises(CurrencyError):
                estimate(replace(self.base, fx_rate=rate))

    def test_unsupported_dates_are_refused(self):
        with self.assertRaises(EstimateError):
            estimate(replace(self.base, start_date=date(2027, 4, 6), end_date=date(2029, 4, 5)))
        with self.assertRaises(EstimateError):
            validate_dates(date(2026, 4, 6), date(2027, 4, 5))

    def test_income_outside_the_swiss_range_is_refused_with_a_clear_message(self):
        with self.assertRaises(SwissTaxError) as ctx:
            estimate(replace(self.base, salary_chf=D("10000"), bonus_chf=D("0")))
        self.assertIn("50,000", str(ctx.exception))

    def test_unknown_scenario_or_treatment_is_refused(self):
        with self.assertRaises(EstimateError):
            estimate(replace(self.base, scenario="nonsense"))
        with self.assertRaises(EstimateError):
            estimate(replace(self.base, moving_treatment="nonsense"))

    def test_assignment_months(self):
        self.assertEqual(assignment_months(date(2026, 4, 6), date(2028, 4, 5)), 24)
        self.assertEqual(assignment_months(date(2026, 4, 6), date(2027, 4, 5)), 12)
        with self.assertRaises(EstimateError):
            assignment_months(date(2026, 4, 6), date(2026, 4, 5))
