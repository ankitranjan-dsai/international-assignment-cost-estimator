# Architecture

This page explains how the estimator is put together and why. It is written for
a reviewer who has read the README and wants to find their way around the code.

## The shape of the application

The estimator is a small server-rendered Django application. There is no
database, no user accounts and no browser-side calculation. A page request goes
in, the services do the arithmetic, and a template draws the result.

```text
browser ──GET──▶ views.py ──▶ forms.py ──▶ services/cost_estimator.py ──▶ templates
                    │            (validate)        │
                    │                              ├─ currency.py        CHF ↔ GBP, rounding
                    │                              ├─ uk_tax.py          UK income tax
                    │                              ├─ swiss_tax.py       hypothetical Swiss tax
                    │                              ├─ social_security.py AHV/IV/EO/ALV, UK NIC fallback
                    │                              ├─ benefits.py        benefit classification
                    │                              └─ gross_up.py        iterative gross-up solver
                    │
                    └────────────▶ services/immigration.py  (independent of the cost engine)
```

Three rules keep the code easy to check:

1. **Views stay thin.** A view reads the request, asks a form to validate it,
   calls one service function and hands the result to a template. It holds no
   tax rules.
2. **Services know nothing about Django.** Everything under
   `assignment/services/` is plain Python that takes values and returns values.
   That is why the tests can call it directly and why
   `scripts/independent_check.py` can import it.
3. **Money is `Decimal` from the first line to the last.** Floats are never used
   for an amount. Rounding to pence happens in one place (`currency.money`).

## Directory map

| Path | What lives there |
|---|---|
| `config/` | Django project settings and URL root. |
| `assignment/views.py`, `urls.py` | The two pages: `/` (cost estimate) and `/immigration/`. |
| `assignment/forms.py` | Form fields, input cleaning and the limits on what is supported. |
| `assignment/services/` | All calculation and rule logic (below). |
| `assignment/templates/assignment/` | `base.html`, the two tab pages and small partials. |
| `assignment/templatetags/formatting.py` | Display filters: `gbp`, `chf`, `neg_gbp`, `multiple`, `bar_percent`. |
| `assignment/static/assignment/styles.css` | The whole stylesheet. No framework, no external fonts. |
| `assignment/tests/` | Automated tests (run with `python manage.py test`). |
| `docs/` | Evidence register, this page, methodology and verification notes. |
| `scripts/` | `check_source_links.py` (re-checks every official URL) and `independent_check.py` (a second, separate calculation). |

## The services

| Module | Responsibility |
|---|---|
| `currency.py` | Converts CHF to GBP by dividing by the rate, validates the rate, rounds to pence. |
| `uk_tax.py` | UK income tax for 2026/27: Personal Allowance with the taper above £100,000, then 20%, 40% and 45%. |
| `swiss_tax.py` | Hypothetical Swiss tax for a single Zurich resident: federal, cantonal and communal, with the supported income range. |
| `social_security.py` | Swiss AHV, IV, EO and ALV for employee and employer, the UK employer NIC and Class 1A fallback, and the text that justifies the choice. |
| `benefits.py` | Turns each assignment benefit into a line with a tax classification and applies the £8,000 relocation limit as one aggregate. |
| `gross_up.py` | Solves `T = UKTax(I + T)` by iteration and reports initial tax, tax-on-tax, residual and iteration count. |
| `cost_estimator.py` | Puts it together for Year 1, Year 2 and combined, and builds the four-section table. |
| `immigration.py` | The Global Business Mobility assessment: eligibility checks, fee schedule, timeline and visit rules. It does not call the cost engine. |
| `sources.py`, `immigration_sources.py` | The official source links that rules and result lines point to. |
| `reference_case.py` | The mandatory test case, in one place, used by the Load button and by the tests. |

### Why the immigration engine is separate

The brief says immigration fees must not be added to the cost table
automatically (decision D-10). `immigration.py` never calls `estimate` and
never reads a cost figure. From `cost_estimator.py` it takes only the date
helper `assignment_months` and the `EstimateError` type, so the two engines
agree on how long the assignment is and on which dates are supported, and
nothing else passes between them. The immigration fees therefore cannot reach
the cost table, and a test checks that no immigration line appears in it.

## How one estimate flows

For each of the two UK tax years the estimator does the following, in
`cost_estimator.estimate`:

1. Convert the CHF inputs to GBP and round each line to pence.
2. Build the benefit lines and classify each as taxable, exempt or part exempt.
3. Work out the hypothetical Swiss tax and the employee's share of Swiss social
   security. These are the **deductions**, because the employee bears them as
   they would at home.
4. Form the income the gross-up starts from: home pay less the hypothetical
   deductions, plus the taxable part of the benefits.
5. Run the gross-up to find the UK tax the employer pays, including the tax on
   that tax.
6. Add the employer charges that apply: the Swiss employer share under the
   primary scenario, or the indicative UK employer NIC and Class 1A under the
   fallback.
7. Apply the formula
   `Employer cost = Home Pay + Assignment Benefits + Employer-Paid Host Tax + Applicable Employer Charges − Hypothetical Deductions`.
8. Divide by home pay for the cost multiple.

Year 1 and Year 2 differ only in the one-off items, which belong to Year 1.
Combined is the sum of the two rounded years, never a recalculation.

## Rounding

- The gross-up runs at full `Decimal` precision.
- Each displayed line is then rounded to pence, half up.
- Every total is the sum of the rounded lines it shows, so a reader adding up
  the table gets the printed total.
- Tax-on-tax is the rounded total tax less the rounded initial tax.

## Errors

Calculation code raises its own error types (`EstimateError`, `SwissTaxError`,
`GrossUpError`, `CurrencyError`, `ImmigrationError`). The view catches those
and shows their plain-English message. Anything unexpected is logged and the
user sees one generic message. A traceback never reaches the page.

## What the application does not store

There are no models, no migrations and no sessions. The database setting is
Django's dummy backend, so nothing is ever written. Both pages use GET, so a
result can be bookmarked. The only secret is Django's `SECRET_KEY`. It is read
from the `DJANGO_SECRET_KEY` environment variable. When debug mode is on and the
variable is not set, a key is generated into a git-ignored file
(`.local_secret_key`) on first run. With debug off, the variable is required and
the app refuses to start without it.

## Decisions that shape the design

The numbered decisions D-01 to D-11 are listed with their reasons in
[`research_sources.md`](research_sources.md#9-design-decisions). The ones that
most affect the code are D-03 (iterative gross-up), D-04 (PDA1 as the primary
social security scenario), D-05 and D-06 (how each benefit is taxed) and D-10
(immigration costs stay out of the cost table).
