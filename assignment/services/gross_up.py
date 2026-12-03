"""Iterative gross-up of employer-paid UK income tax.

When the employer pays the employee's UK income tax, that payment is itself
taxable income. With I the income before the employer-paid tax and T the
employer-paid tax:

    T = UKTax(I + T)

HMRC's own worked example (PAYE72028) uses one flat rate, where the answer is a
single division. UK income tax has three rates and an allowance taper, so there
is no single multiplier: the marginal rate changes as T is added. The equation is
solved by fixed-point iteration, T(n+1) = UKTax(I + T(n)), starting from
T(0) = UKTax(I). Each step uses a marginal rate below 100%, so the steps shrink
and the sequence settles. The result is then checked against the equation.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Callable

from .currency import to_decimal

DEFAULT_TOLERANCE = Decimal("0.000001")
DEFAULT_MAX_ITERATIONS = 500


class GrossUpError(RuntimeError):
    """Raised when the gross-up does not converge or fails its own check."""


@dataclass(frozen=True)
class GrossUpResult:
    initial_income: Decimal
    initial_tax: Decimal  # UKTax(I), before any tax-on-tax
    total_tax: Decimal  # T, the converged employer-paid tax
    iterations: int
    residual: Decimal  # |T - UKTax(I + T)| at the answer
    history: tuple

    @property
    def tax_on_tax(self) -> Decimal:
        """Extra tax caused by the employer paying the tax."""
        return self.total_tax - self.initial_tax

    @property
    def grossed_up_income(self) -> Decimal:
        return self.initial_income + self.total_tax


def gross_up(
    initial_income,
    tax_function: Callable[[Decimal], Decimal],
    tolerance=DEFAULT_TOLERANCE,
    max_iterations=DEFAULT_MAX_ITERATIONS,
) -> GrossUpResult:
    income = to_decimal(initial_income)
    tolerance = to_decimal(tolerance)
    if income < 0:
        raise GrossUpError("Initial income cannot be negative.")
    if tolerance <= 0 or max_iterations < 1:
        raise GrossUpError("The tolerance and iteration limit must be positive.")

    initial_tax = tax_function(income)
    tax = initial_tax
    history = [tax]
    for iteration in range(1, max_iterations + 1):
        next_tax = tax_function(income + tax)
        history.append(next_tax)
        step = abs(next_tax - tax)
        tax = next_tax
        if step <= tolerance:
            residual = abs(tax - tax_function(income + tax))
            if residual > tolerance:
                raise GrossUpError(
                    "The gross-up settled but did not satisfy T = UKTax(I + T) "
                    f"(residual {residual})."
                )
            return GrossUpResult(
                initial_income=income,
                initial_tax=initial_tax,
                total_tax=tax,
                iterations=iteration,
                residual=residual,
                history=tuple(history),
            )
    raise GrossUpError(
        f"The tax gross-up did not converge within {max_iterations} iterations."
    )
