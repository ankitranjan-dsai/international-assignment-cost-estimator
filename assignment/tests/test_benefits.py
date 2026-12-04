"""Assignment benefits and the GBP 8,000 relocation exemption (an aggregate limit)."""

from decimal import Decimal

from django.test import SimpleTestCase

from assignment.services import benefits as ben

D = Decimal


def build(**overrides):
    values = dict(
        annual_housing_gbp=36000, cash_allowance_gbp=0, moving_gbp=0, temporary_accommodation_gbp=0,
    )
    values.update(overrides)
    return {line.key: line for line in ben.build_benefits(**values)}


class RelocationLimitTests(SimpleTestCase):
    def test_mandatory_case_splits_the_excess_pro_rata(self):
        lines = build(cash_allowance_gbp="4545.45", moving_gbp=6000, temporary_accommodation_gbp=4000)
        # 10,000 qualifying against one 8,000 limit: 2,000 excess, shared 60:40.
        self.assertEqual(lines["moving"].taxable, D("1200.00"))
        self.assertEqual(lines["moving"].exempt, D("4800.00"))
        self.assertEqual(lines["temporary"].taxable, D("800.00"))
        self.assertEqual(lines["temporary"].exempt, D("3200.00"))

    def test_limit_is_applied_once_not_per_item(self):
        lines = build(moving_gbp=6000, temporary_accommodation_gbp=4000)
        exempt = lines["moving"].exempt + lines["temporary"].exempt
        self.assertEqual(exempt, D("8000.00"))

    def test_each_item_below_the_limit_but_together_above_it(self):
        lines = build(moving_gbp=5000, temporary_accommodation_gbp=5000)
        taxable = lines["moving"].taxable + lines["temporary"].taxable
        self.assertEqual(taxable, D("2000.00"))

    def test_total_at_exactly_the_limit_is_fully_exempt(self):
        lines = build(moving_gbp=5000, temporary_accommodation_gbp=3000)
        self.assertEqual(lines["moving"].taxable + lines["temporary"].taxable, 0)

    def test_total_below_the_limit_is_fully_exempt(self):
        lines = build(moving_gbp=1000)
        self.assertEqual(lines["moving"].taxable, 0)
        self.assertEqual(lines["moving"].tax_class, ben.TAX_EXEMPT)

    def test_excess_never_gets_lost_to_rounding(self):
        for moving, temp in ((3333.33, 6666.67), (7000, 1000.01), (123.45, 9999.99)):
            lines = build(moving_gbp=moving, temporary_accommodation_gbp=temp)
            total = D(str(moving)) + D(str(temp))
            expected_taxable = max(D("0"), total - D("8000"))
            got = lines["moving"].taxable + lines["temporary"].taxable
            self.assertEqual(got, expected_taxable.quantize(D("0.01")), (moving, temp))
            for line in (lines["moving"], lines["temporary"]):
                self.assertEqual(line.taxable + line.exempt, line.amount)

    def test_no_amount_is_not_flagged_as_taxable(self):
        lines = build()
        self.assertEqual(lines["moving"].taxable, 0)
        self.assertIn("No amount", lines["moving"].classification)

    def test_cash_allowance_is_taxable_by_default_and_outside_the_pool(self):
        lines = build(cash_allowance_gbp=4545.45, moving_gbp=8000)
        self.assertEqual(lines["cash"].taxable, D("4545.45"))
        # The cash does not use up the limit, so the 8,000 moving cost stays exempt.
        self.assertEqual(lines["moving"].taxable, 0)

    def test_cash_allowance_can_be_switched_to_qualifying(self):
        lines = build(
            cash_allowance_gbp=4000, moving_gbp=6000, cash_treatment=ben.TREAT_QUALIFYING)
        taxable = sum(lines[key].taxable for key in ("cash", "moving"))
        self.assertEqual(taxable, D("2000.00"))

    def test_moving_can_be_forced_taxable(self):
        lines = build(moving_gbp=6000, moving_treatment=ben.TREAT_TAXABLE)
        self.assertEqual(lines["moving"].taxable, D("6000.00"))

    def test_forcing_one_item_taxable_frees_the_limit_for_the_other(self):
        lines = build(moving_gbp=6000, temporary_accommodation_gbp=4000,
                      moving_treatment=ben.TREAT_TAXABLE)
        self.assertEqual(lines["temporary"].taxable, 0)


class HousingTests(SimpleTestCase):
    def test_rent_is_always_taxable_and_never_exempt(self):
        lines = build()
        self.assertEqual(lines["housing"].taxable, D("36000.00"))
        self.assertEqual(lines["housing"].exempt, 0)
        self.assertEqual(lines["housing"].tax_class, ben.TAX_TAXABLE)

    def test_housing_is_not_part_of_the_relocation_limit(self):
        lines = build(moving_gbp=8000)
        self.assertEqual(lines["housing"].taxable, D("36000.00"))
        self.assertEqual(lines["moving"].taxable, 0)


class TotalsTests(SimpleTestCase):
    def test_totals(self):
        lines = ben.build_benefits(
            annual_housing_gbp=36000, cash_allowance_gbp="4545.45", moving_gbp=6000,
            temporary_accommodation_gbp=4000)
        self.assertEqual(ben.amount_total(lines), D("50545.45"))
        self.assertEqual(ben.taxable_total(lines), D("36000") + D("4545.45") + D("2000"))

    def test_every_line_has_sources_and_a_classification(self):
        for line in ben.build_benefits(
                annual_housing_gbp=36000, cash_allowance_gbp=1, moving_gbp=1, temporary_accommodation_gbp=1):
            self.assertTrue(line.sources, line.key)
            self.assertTrue(line.classification, line.key)
