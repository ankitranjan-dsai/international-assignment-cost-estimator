"""The iterative gross-up of employer-paid tax."""

from decimal import Decimal

from django.test import SimpleTestCase

from assignment.services import gross_up as gu
from assignment.services.uk_tax import income_tax

D = Decimal


def flat(rate):
    rate = D(rate)
    return lambda income: income * rate


class GrossUpTests(SimpleTestCase):
    def test_flat_rate_matches_the_closed_form(self):
        # With one flat rate r: T = r * (I + T)  =>  T = r * I / (1 - r)
        result = gu.gross_up(1000, flat("0.40"))
        self.assertAlmostEqual(float(result.total_tax), 1000 * 0.4 / 0.6, places=4)

    def test_tax_on_tax_is_reported_separately(self):
        result = gu.gross_up(1000, flat("0.40"))
        self.assertEqual(result.initial_tax, D("400"))
        self.assertEqual(result.tax_on_tax, result.total_tax - result.initial_tax)
        self.assertGreater(result.tax_on_tax, 0)

    def test_answer_satisfies_the_equation(self):
        for income in (20000, 60000, 110000, 158466.10, 400000):
            with self.subTest(income=income):
                result = gu.gross_up(income, income_tax)
                self.assertLessEqual(
                    abs(result.total_tax - income_tax(D(str(income)) + result.total_tax)),
                    D("0.000001"),
                )
                self.assertLessEqual(result.residual, D("0.000001"))

    def test_iterations_are_recorded_and_bounded(self):
        result = gu.gross_up(158466.10, income_tax)
        self.assertGreater(result.iterations, 1)
        self.assertLess(result.iterations, 500)
        self.assertEqual(len(result.history), result.iterations + 1)

    def test_no_single_multiplier_shortcut(self):
        # Income that starts in the 40% band and is pushed into the 45% band by the
        # tax itself. One multiplier cannot follow that, so the iteration must differ.
        income = D("90000")
        result = gu.gross_up(income, income_tax)
        for rate in ("0.20", "0.40", "0.45"):
            shortcut = income_tax(income) / (1 - D(rate))
            self.assertNotEqual(result.total_tax.quantize(D("0.01")), shortcut.quantize(D("0.01")), rate)

    def test_a_flat_multiplier_does_happen_to_work_once_income_is_wholly_in_the_top_band(self):
        # Worth knowing: when I is already above 125,140 every extra pound is taxed at 45%,
        # so T = UKTax(I) / 0.55 exactly. The solver does not rely on that.
        income = D("158466.10")
        result = gu.gross_up(income, income_tax)
        self.assertEqual(
            result.total_tax.quantize(D("0.01")),
            (income_tax(income) / D("0.55")).quantize(D("0.01")),
        )

    def test_zero_income_needs_no_tax(self):
        result = gu.gross_up(0, income_tax)
        self.assertEqual(result.total_tax, 0)

    def test_income_below_allowance_has_no_tax_on_tax(self):
        result = gu.gross_up(10000, income_tax)
        self.assertEqual(result.total_tax, 0)

    def test_full_rate_tax_does_not_converge_and_says_so(self):
        # A 100% rate has no finite answer: T = I + T has no solution.
        with self.assertRaises(gu.GrossUpError) as ctx:
            gu.gross_up(1000, flat("1.0"), max_iterations=50)
        self.assertIn("did not converge", str(ctx.exception))

    def test_iteration_guard_is_enforced(self):
        with self.assertRaises(gu.GrossUpError):
            gu.gross_up(1000, flat("0.99"), max_iterations=5)

    def test_bad_arguments_are_refused(self):
        with self.assertRaises(gu.GrossUpError):
            gu.gross_up(-1, income_tax)
        with self.assertRaises(gu.GrossUpError):
            gu.gross_up(1000, income_tax, tolerance=0)
        with self.assertRaises(gu.GrossUpError):
            gu.gross_up(1000, income_tax, max_iterations=0)

    def test_a_tax_function_that_never_settles_is_caught(self):
        # Alternates between two values, so it can never meet the tolerance.
        toggle = {"n": 0}

        def wobble(income):
            toggle["n"] += 1
            return D("100") if toggle["n"] % 2 else D("200")

        with self.assertRaises(gu.GrossUpError):
            gu.gross_up(1000, wobble, max_iterations=20)
