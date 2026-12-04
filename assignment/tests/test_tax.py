"""UK income tax, Swiss social security, Swiss hypothetical tax and currency."""

from decimal import Decimal

from django.test import SimpleTestCase

from assignment.services import currency, social_security, swiss_tax, uk_tax

from .federal_rows import OFFICIAL_SINGLE_ROWS

D = Decimal


class UkIncomeTaxTests(SimpleTestCase):
    def test_nothing_due_inside_personal_allowance(self):
        self.assertEqual(uk_tax.income_tax(0), 0)
        self.assertEqual(uk_tax.income_tax(12570), 0)

    def test_basic_rate_band(self):
        # (50,270 - 12,570) = 37,700 taxed at 20%
        self.assertEqual(uk_tax.income_tax(50270), D("7540"))

    def test_higher_rate_starts_above_the_basic_band(self):
        self.assertEqual(uk_tax.income_tax(60270), D("7540") + D("10000") * D("0.40"))

    def test_boundary_at_100k(self):
        # No taper yet at exactly 100,000.
        self.assertEqual(uk_tax.personal_allowance(100000), D("12570"))
        self.assertEqual(uk_tax.income_tax(100000), D("7540") + D("49730") * D("0.40") - D("0"))

    def test_allowance_taper_is_one_pound_per_two(self):
        self.assertEqual(uk_tax.personal_allowance(110000), D("12570") - D("5000"))
        self.assertEqual(uk_tax.personal_allowance(125140), 0)
        self.assertEqual(uk_tax.personal_allowance(200000), 0)

    def test_effective_marginal_rate_in_the_taper_is_sixty_percent(self):
        step = uk_tax.income_tax(110100) - uk_tax.income_tax(110000)
        self.assertEqual(step, D("60"))

    def test_additional_rate_above_125140(self):
        base = uk_tax.income_tax(125140)
        self.assertEqual(uk_tax.income_tax(135140) - base, D("4500"))

    def test_known_total_at_125140(self):
        # No allowance: 37,700 at 20% + (125,140 - 37,700) at 40%
        self.assertEqual(uk_tax.income_tax(125140), D("7540") + D("87440") * D("0.40"))

    def test_tax_never_decreases_as_income_rises(self):
        previous = D("-1")
        for income in range(0, 300001, 2500):
            tax = uk_tax.income_tax(income)
            self.assertGreaterEqual(tax, previous, income)
            previous = tax

    def test_breakdown_adds_up_to_total(self):
        breakdown = uk_tax.tax_breakdown(158466.10)
        self.assertEqual(breakdown.total_tax, uk_tax.income_tax(158466.10))
        self.assertEqual(
            breakdown.basic_tax + breakdown.higher_tax + breakdown.additional_tax,
            breakdown.total_tax,
        )
        self.assertEqual(breakdown.personal_allowance, 0)

    def test_accepts_strings_and_decimals(self):
        self.assertEqual(uk_tax.income_tax("50270"), uk_tax.income_tax(D("50270")))


class SwissSocialSecurityTests(SimpleTestCase):
    def test_mandatory_case_per_side(self):
        result = social_security.swiss_social_security(170000)
        self.assertEqual(result.employee_total, D("10640.20"))
        self.assertEqual(result.employer_total, D("10640.20"))

    def test_unemployment_insurance_stops_at_the_ceiling(self):
        below = social_security.swiss_social_security(148200)
        above = social_security.swiss_social_security(300000)
        # AHV/IV/EO keeps growing; ALV does not.
        self.assertEqual(above.employee_total - below.employee_total, D("151800") * D("0.053"))

    def test_low_wage(self):
        result = social_security.swiss_social_security(50000)
        self.assertEqual(result.employee_total, D("50000") * D("0.064"))

    def test_uk_fallback_helpers(self):
        self.assertEqual(social_security.uk_employer_class_1(5000), 0)
        self.assertEqual(social_security.uk_employer_class_1(105000), D("15000"))
        self.assertEqual(social_security.uk_class_1a(10000), D("1500"))


class SwissFederalTaxTests(SimpleTestCase):
    def test_every_official_row_matches(self):
        """All 112 rows of the official ESTV table for single persons."""
        self.assertEqual(len(OFFICIAL_SINGLE_ROWS), 112)
        for income, expected in OFFICIAL_SINGLE_ROWS:
            with self.subTest(income=income):
                self.assertEqual(
                    swiss_tax.federal_tax_unrounded(D(income)).quantize(D("0.01")),
                    D(expected),
                )

    def test_income_is_truncated_to_the_hundred_below(self):
        self.assertEqual(swiss_tax.federal_tax(D("100049.99")), swiss_tax.federal_tax(D("100000")))

    def test_result_is_floored_to_five_rappen(self):
        for income in range(20000, 200000, 1700):
            tax = swiss_tax.federal_tax(income)
            self.assertEqual(tax % D("0.05"), 0, income)

    def test_below_the_first_threshold_is_zero(self):
        self.assertEqual(swiss_tax.federal_tax(15199), 0)

    def test_flat_rate_at_the_top(self):
        self.assertEqual(swiss_tax.federal_tax(1000000), D("115000.00"))


class ZurichTests(SimpleTestCase):
    def test_zero_band(self):
        self.assertEqual(swiss_tax.zurich_simple_tax(7000), 0)

    def test_first_band_after_the_zero_band(self):
        self.assertEqual(swiss_tax.zurich_simple_tax(12000), D("100"))  # 5,000 at 2%

    def test_top_rate_above_the_last_band(self):
        at_top = swiss_tax.zurich_simple_tax(266700)
        self.assertEqual(swiss_tax.zurich_simple_tax(276700) - at_top, D("1300"))

    def test_monotonic(self):
        previous = D("-1")
        for income in range(0, 600001, 5000):
            tax = swiss_tax.zurich_simple_tax(income)
            self.assertGreaterEqual(tax, previous)
            previous = tax


class HypotheticalSwissTaxTests(SimpleTestCase):
    def setUp(self):
        self.social = social_security.swiss_social_security(170000).employee_total
        self.result = swiss_tax.hypothetical_swiss_tax(170000, self.social)

    def test_deduction_chain(self):
        self.assertEqual(self.result.net_salary, D("170000") - D("10640.20"))
        self.assertEqual(self.result.professional_costs, D("4000"))  # capped
        self.assertEqual(self.result.taxable_income_zurich, self.result.net_salary - 4000 - 2900)
        self.assertEqual(self.result.taxable_income_federal, self.result.net_salary - 4000 - 1800)

    def test_cantonal_and_communal_use_the_zurich_multipliers(self):
        self.assertEqual(self.result.cantonal_tax, self.result.simple_state_tax * D("0.95"))
        self.assertEqual(self.result.communal_tax, self.result.simple_state_tax * D("1.19"))

    def test_total_is_the_sum_of_three_parts(self):
        self.assertEqual(
            self.result.total_income_tax,
            self.result.federal_tax + self.result.cantonal_tax + self.result.communal_tax,
        )

    def test_responds_to_salary(self):
        higher = swiss_tax.hypothetical_swiss_tax(
            190000, social_security.swiss_social_security(190000).employee_total)
        self.assertGreater(higher.total_income_tax, self.result.total_income_tax)

    def test_never_decreases_across_the_supported_range(self):
        previous = D("-1")
        for gross in range(50000, 500001, 10000):
            social = social_security.swiss_social_security(gross).employee_total
            total = swiss_tax.hypothetical_swiss_tax(gross, social).total_income_tax
            self.assertGreaterEqual(total, previous, gross)
            previous = total

    def test_outside_the_supported_range_is_refused(self):
        for gross in (49999, 500001, 0):
            with self.subTest(gross=gross):
                with self.assertRaises(swiss_tax.SwissTaxError):
                    swiss_tax.hypothetical_swiss_tax(gross, 0)

    def test_range_edges_are_accepted(self):
        for gross in (50000, 500000):
            swiss_tax.hypothetical_swiss_tax(gross, 0)

    def test_social_security_cannot_exceed_income(self):
        with self.assertRaises(swiss_tax.SwissTaxError):
            swiss_tax.hypothetical_swiss_tax(100000, 100001)


class CurrencyTests(SimpleTestCase):
    def test_chf_divided_by_the_rate(self):
        self.assertEqual(currency.chf_to_gbp(5000, "1.10"), D("4545.45"))

    def test_round_trip_is_close(self):
        gbp = currency.chf_to_gbp(1000, "1.25")
        self.assertEqual(gbp, D("800.00"))
        self.assertEqual(currency.gbp_to_chf(gbp, "1.25"), D("1000.00"))

    def test_rate_must_be_usable(self):
        for bad in ("0", "-1", "0.49", "2.01"):
            with self.subTest(rate=bad):
                with self.assertRaises(currency.CurrencyError):
                    currency.validate_rate(bad)

    def test_rejects_text_and_non_finite_numbers(self):
        for bad in ("abc", "NaN", "Infinity", ""):
            with self.subTest(value=bad):
                with self.assertRaises(currency.CurrencyError):
                    currency.to_decimal(bad)

    def test_rounding_is_half_up_to_the_penny(self):
        self.assertEqual(currency.money("0.005"), D("0.01"))
        self.assertEqual(currency.money("0.004"), D("0.00"))
