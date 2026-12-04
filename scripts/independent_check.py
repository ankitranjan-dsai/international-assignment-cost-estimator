#!/usr/bin/env python3
"""Independent check of the mandatory test case.

This re-does the calculation a different way from the application so that the
two can be compared:

* exact fractions, with no rounding until the end (the application rounds each
  line to pence);
* the employer-paid UK tax solved in closed form, by finding the straight-line
  section of the UK tax curve that the answer falls in (the application
  iterates);
* the Swiss tariffs and thresholds typed in again from the source register, not
  imported from the application.

It does NOT make the Swiss tariff data independent of the register: it checks
the arithmetic and the logic, not the register's own figures. The federal tariff
is checked separately, row by row, against the official ESTV table in the tests.

Usage:  python scripts/independent_check.py
Exit status is 0 when every figure agrees with the application to within 10p.
"""

import sys
from fractions import Fraction as F
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

TOLERANCE = F(10, 100)  # GBP 0.10 per year total

# ---- Case (register: mandatory test case) --------------------------------
SALARY_CHF, BONUS_CHF = F(150000), F(20000)
RATE = F(110, 100)
HOUSING_PER_YEAR = F(3000) * 12
CASH_CHF, MOVING, TEMP = F(5000), F(6000), F(4000)

# ---- UK 2026/27 -----------------------------------------------------------
PA, TAPER_FROM, ADD_FROM = F(12570), F(100000), F(125140)
BASIC_BAND = F(37700)


def uk_tax(x: F) -> F:
    pa = PA if x <= TAPER_FROM else max(F(0), PA - (x - TAPER_FROM) / 2)
    taxable = max(F(0), x - pa)
    basic = min(taxable, BASIC_BAND)
    higher = max(F(0), min(taxable, ADD_FROM) - BASIC_BAND)
    additional = max(F(0), taxable - ADD_FROM)
    return basic * F(20, 100) + higher * F(40, 100) + additional * F(45, 100)


def solve_gross_up(income: F) -> F:
    """Find T with T = uk_tax(income + T) by solving each straight section."""
    # The tax curve is a straight line between these gross incomes.
    knots = [F(0), PA, PA + BASIC_BAND, TAPER_FROM, ADD_FROM, F(10) ** 9]
    for lo, hi in zip(knots, knots[1:]):
        a = uk_tax(lo)
        slope = (uk_tax(hi) - a) / (hi - lo)
        # tax(x) = a + slope (x - lo);  T = a + slope (income + T - lo)
        t = (a + slope * (income - lo)) / (1 - slope)
        if lo <= income + t <= hi:
            return t
    raise RuntimeError("no section found")


# ---- Switzerland 2026 (typed from the register) ---------------------------
def swiss_social_security(gross: F) -> F:
    return gross * F(53, 1000) + min(gross, F(148200)) * F(11, 1000)


FED = [  # lower bound, base tax, rate per CHF 100 taxable
    (15200, F("0"), F("0.77")), (33200, F("138.60"), F("0.88")), (43500, F("229.20"), F("2.64")),
    (58000, F("612.00"), F("2.97")), (76200, F("1152.50"), F("5.94")), (82100, F("1502.95"), F("6.60")),
    (108900, F("3271.75"), F("8.80")), (141500, F("6140.55"), F("11.00")),
    (185100, F("10936.55"), F("13.20")), (793900, F("91298.15"), F("13.20")),
]


def swiss_federal(taxable: F) -> F:
    income = F(int(taxable // 100) * 100)
    if income < 15200:
        return F(0)
    if income >= 794000:
        tax = income * F(115, 1000)
    else:
        lower, base, rate = [row for row in FED if income >= row[0]][-1]
        tax = base + (income - lower) / 100 * rate
    return F(int(tax * 20)) / 20  # floor to 5 centimes


ZH = [(0, 7000, 0), (7000, 12000, 2), (12000, 16800, 3), (16800, 24800, 4), (24800, 34500, 5),
      (34500, 45700, 6), (45700, 58800, 7), (58800, 76400, 8), (76400, 110400, 9),
      (110400, 144100, 10), (144100, 197400, 11), (197400, 266700, 12), (266700, 10**12, 13)]


def zurich_simple(taxable: F) -> F:
    return sum((max(F(0), min(taxable, F(hi)) - F(lo)) * F(rate, 100) for lo, hi, rate in ZH), F(0))


def hypothetical(gross: F):
    ss = swiss_social_security(gross)
    net = gross - ss
    prof = min(F(4000), max(F(2000), net * F(3, 100)))
    simple = zurich_simple(net - prof - F(2900))
    return {
        "federal": swiss_federal(net - prof - F(1800)),
        "cantonal": simple * F(95, 100),
        "communal": simple * F(119, 100),
        "ss": ss,
    }


# ---- One year -------------------------------------------------------------
def year(first_year: bool):
    gross = SALARY_CHF + BONUS_CHF
    home = gross / RATE
    ded = {k: v / RATE for k, v in hypothetical(gross).items()}
    deductions = sum(ded.values(), F(0))

    cash = CASH_CHF / RATE if first_year else F(0)
    moving, temp = (MOVING, TEMP) if first_year else (F(0), F(0))
    exempt = min(F(8000), moving + temp)
    benefits = HOUSING_PER_YEAR + cash + moving + temp
    taxable = HOUSING_PER_YEAR + cash + (moving + temp - exempt)

    income = home - deductions + taxable
    host_tax = solve_gross_up(income)
    employer_ss = swiss_social_security(gross) / RATE  # PDA1: Swiss employer share
    cost = home + benefits + host_tax + employer_ss - deductions
    return {"home": home, "cost": cost, "host_tax": host_tax, "initial_tax": uk_tax(income),
            "income": income, "deductions": deductions, "benefits": benefits}


def main() -> int:
    y1, y2 = year(True), year(False)
    expected = {
        "year1": y1["cost"], "year2": y2["cost"], "combined": y1["cost"] + y2["cost"],
    }
    multiples = {
        "year1": y1["cost"] / y1["home"], "year2": y2["cost"] / y2["home"],
        "combined": (y1["cost"] + y2["cost"]) / (y1["home"] + y2["home"]),
    }

    from assignment.services.reference_case import reference_inputs
    from assignment.services.cost_estimator import estimate

    result = estimate(reference_inputs())
    actual = dict(zip(("year1", "year2", "combined"), result.employer_cost))
    actual_mult = dict(zip(("year1", "year2", "combined"), result.cost_multiple))

    ok = True
    print(f"{'':10}{'independent':>16}{'application':>16}{'difference':>14}{'multiple (ind.)':>18}{'multiple (app)':>16}")
    for key in ("year1", "year2", "combined"):
        e, a = expected[key], F(actual[key])
        diff = a - e
        flag = abs(diff) <= TOLERANCE * (2 if key == "combined" else 1)
        ok &= flag
        print(f"{key:10}{float(e):>16,.2f}{float(a):>16,.2f}{float(diff):>14,.4f}"
              f"{float(multiples[key]):>18.4f}{float(actual_mult[key]):>16.4f}  {'ok' if flag else 'MISMATCH'}")
    print()
    for n, y in ((1, y1), (2, y2)):
        print(f"Year {n}: income before tax {float(y['income']):,.2f}; initial UK tax {float(y['initial_tax']):,.2f}; "
              f"total employer-paid UK tax {float(y['host_tax']):,.2f}; tax on tax {float(y['host_tax'] - y['initial_tax']):,.2f}")
    print("\nRESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
