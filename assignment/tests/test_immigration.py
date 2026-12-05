"""Immigration assessment: fees, part-year rules, checks, timeline, visits."""

from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from assignment.services import immigration as im

D = Decimal
TODAY = date(2026, 12, 2)


def assess(salary="136363.64", months=36, start=date(2026, 4, 6), end=date(2028, 4, 5), **kw):
    return im.assess(im.ImmigrationInputs(
        annual_salary_gbp=D(str(salary)), months_with_employer=months,
        start_date=start, end_date=end, today=kw.pop("today", TODAY), **kw))


def status(result, key):
    return next(c.status for c in result.checks if c.key == key)


class HealthSurchargeTests(SimpleTestCase):
    def test_part_year_rules(self):
        expected = {
            # The visa is the certificate period plus 14 days (IM-13), and the charge follows
            # the visa length (IM-14, Order art. 4): a part year of 6 months or less is half a year,
            # a part year of more than 6 months is a full year.
            1: "0", 3: "0", 5: "0",          # visa of 6 months or less: not payable from outside the UK
            6: "1", 11: "1",                 # 6 months + 14 days up to 11 months + 14 days: one year
            12: "1.5", 17: "1.5",            # 12 months + 14 days: a year and a half
            18: "2", 23: "2",                # 18 months + 14 days: two years
            24: "2.5",                       # 24 months + 14 days: two years and a half
        }
        for months, years in expected.items():
            with self.subTest(months=months):
                self.assertEqual(im.ihs_years(months), D(years))

    def test_amounts(self):
        self.assertEqual(im.ihs_amount(5), D("0.00"))
        self.assertEqual(im.ihs_amount(6), D("1035.00"))
        self.assertEqual(im.ihs_amount(12), D("1552.50"))
        self.assertEqual(im.ihs_amount(18), D("2070.00"))
        self.assertEqual(im.ihs_amount(24), D("2587.50"))

    def test_certificate_only_figures_are_kept_for_comparison(self):
        # What the charge would be if the visa ended exactly on the certificate date.
        self.assertEqual(im.ihs_amount_certificate_only(24), D("2070.00"))
        self.assertEqual(im.ihs_amount_certificate_only(12), D("1035.00"))
        self.assertEqual(im.ihs_amount(24) - im.ihs_amount_certificate_only(24), D("517.50"))

    def test_beyond_24_months_is_refused_not_guessed(self):
        with self.assertRaises(im.ImmigrationError):
            im.ihs_years(25)

    def test_zero_months_is_refused(self):
        with self.assertRaises(im.ImmigrationError):
            im.ihs_years(0)


class SkillsChargeTests(SimpleTestCase):
    def test_large_sponsor_steps(self):
        expected = {5: "0", 6: "1320", 12: "1320", 13: "1980", 18: "1980", 19: "2640", 24: "2640"}
        for months, amount in expected.items():
            with self.subTest(months=months):
                self.assertEqual(im.isc_amount(months, im.SPONSOR_LARGE), D(amount))

    def test_small_sponsor_steps(self):
        expected = {5: "0", 12: "480", 13: "720", 24: "960"}
        for months, amount in expected.items():
            with self.subTest(months=months):
                self.assertEqual(im.isc_amount(months, im.SPONSOR_SMALL), D(amount))

    def test_unknown_sponsor_size_is_refused(self):
        with self.assertRaises(im.ImmigrationError):
            im.isc_amount(12, "enormous")


class VisaFeeTests(SimpleTestCase):
    def test_fee_by_length(self):
        self.assertEqual(im.visa_fee(24), D("819.00"))
        self.assertEqual(im.visa_fee(36), D("819.00"))
        self.assertEqual(im.visa_fee(37), D("1618.00"))


class CalendarTests(SimpleTestCase):
    def test_add_months_keeps_the_day_when_it_exists(self):
        self.assertEqual(im.add_months(date(2026, 4, 6), 24), date(2028, 4, 6))

    def test_add_months_clamps_to_month_end(self):
        self.assertEqual(im.add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(im.add_months(date(2027, 12, 15), -3), date(2027, 9, 15))


class MandatoryCaseAssessmentTests(SimpleTestCase):
    def setUp(self):
        self.result = assess()

    def test_required_costs(self):
        amounts = {c.key: c.amount for c in self.result.required_costs}
        self.assertEqual(amounts, {
            "visa_fee": D("819.00"), "ihs": D("2587.50"), "cos": D("525.00"), "isc": D("2640.00")})

    def test_totals(self):
        self.assertEqual(self.result.required_total, D("6571.50"))
        self.assertEqual(self.result.employer_only_total, D("3165.00"))
        self.assertEqual(self.result.policy_dependent_total, D("3406.50"))

    def test_optional_costs_are_not_added_to_the_required_total(self):
        keys = {c.key for c in self.result.optional_costs}
        self.assertEqual(keys, {"sponsor_licence", "priority", "super_priority"})
        self.assertEqual(self.result.selected_options_total, 0)
        self.assertEqual(self.result.total_with_selected_options, self.result.required_total)

    def test_priority_selection_is_added_only_when_chosen(self):
        self.assertEqual(assess(priority=im.PRIORITY_STANDARD).selected_options_total, D("500"))
        self.assertEqual(assess(priority=im.PRIORITY_SUPER).selected_options_total, D("1000"))
        self.assertEqual(assess(priority=im.PRIORITY_SUPER).total_with_selected_options, D("7571.50"))

    def test_skills_charge_is_labelled_as_not_recoverable(self):
        isc = next(c for c in self.result.required_costs if c.key == "isc")
        self.assertIn("must not", isc.note.lower())

    def test_small_sponsor_lowers_the_skills_charge(self):
        small = assess(sponsor_size=im.SPONSOR_SMALL)
        self.assertEqual(next(c.amount for c in small.required_costs if c.key == "isc"), D("960.00"))

    def test_every_cost_and_check_carries_a_source(self):
        for item in (*self.result.required_costs, *self.result.optional_costs):
            self.assertTrue(item.sources, item.key)
        for check in self.result.checks:
            self.assertTrue(check.sources, check.key)

    def test_items_the_tool_cannot_know_are_not_marked_as_met(self):
        for key in ("route", "salary", "sponsor", "maintenance", "passport"):
            self.assertEqual(status(self.result, key), im.CONFIRM, key)

    def test_prior_employment_and_max_stay_are_met_on_the_given_information(self):
        self.assertEqual(status(self.result, "prior_employment"), im.MET)
        self.assertEqual(status(self.result, "max_stay"), im.MET)
        detail = next(c.detail for c in self.result.checks if c.key == "max_stay")
        self.assertIn("On the information given", detail)

    def test_past_dates_make_the_timeline_illustrative(self):
        self.assertTrue(self.result.timeline_is_illustrative)
        self.assertTrue(any("illustrative" in w.lower() for w in self.result.warnings))

    def test_future_dates_give_a_real_timeline(self):
        result = assess(start=date(2027, 4, 6), end=date(2029, 4, 5))
        self.assertFalse(result.timeline_is_illustrative)
        earliest = next(t for t in result.timeline if t.label.startswith("Earliest"))
        self.assertEqual(earliest.when, date(2027, 1, 6))

    def test_permission_runs_to_certificate_end_plus_14_days(self):
        last = self.result.timeline[-1]
        self.assertEqual(last.when, date(2028, 4, 19))

    def test_24_month_assignment_carries_the_surcharge_caveat(self):
        self.assertTrue(any("official calculator" in w for w in self.result.warnings))

    def test_visits_cover_the_eta_and_standard_visitor(self):
        text = " ".join(f"{v}" for v in self.result.visits)
        self.assertIn("£20", text)
        self.assertIn("£135", text)

    def test_employer_duties_are_listed(self):
        self.assertGreaterEqual(len(self.result.employer_duties), 3)


class ThresholdTests(SimpleTestCase):
    def test_below_the_minimum_salary_is_not_met(self):
        self.assertEqual(status(assess(salary="52499.99"), "salary"), im.NOT_MET)
        self.assertEqual(status(assess(salary="52500"), "salary"), im.CONFIRM)

    def test_short_service_below_the_higher_threshold_is_not_met(self):
        result = assess(salary="60000", months=11)
        self.assertEqual(status(result, "prior_employment"), im.NOT_MET)
        self.assertTrue(any("12 months" in w for w in result.warnings))

    def test_twelve_months_is_enough_below_the_higher_threshold(self):
        self.assertEqual(status(assess(salary="60000", months=12), "prior_employment"), im.MET)

    def test_higher_salary_removes_the_service_requirement_and_extends_the_stay_limit(self):
        result = assess(salary="73900", months=2)
        self.assertEqual(status(result, "prior_employment"), im.MET)
        detail = next(c.detail for c in result.checks if c.key == "max_stay")
        self.assertIn("9 years in any 10", detail)


class GuardTests(SimpleTestCase):
    def test_only_swiss_nationals(self):
        with self.assertRaises(im.ImmigrationError):
            assess(nationality="FR")

    def test_unknown_sponsor_or_priority_refused(self):
        with self.assertRaises(im.ImmigrationError):
            assess(sponsor_size="huge")
        with self.assertRaises(im.ImmigrationError):
            assess(priority="warp")

    def test_end_before_start_refused(self):
        with self.assertRaises(im.ImmigrationError):
            assess(start=date(2026, 4, 6), end=date(2026, 4, 5))

    def test_over_24_months_refused(self):
        with self.assertRaises(im.ImmigrationError):
            assess(start=date(2026, 4, 6), end=date(2029, 4, 5))
