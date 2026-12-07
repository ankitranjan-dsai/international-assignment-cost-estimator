# Verification report

This page records what was checked between 2 and 5 December 2026, how it was
checked, what the result was, and what was not checked. Each result carries its
own date. Where a check was not done, it says so
rather than implying it was.

Related pages: [`research_sources.md`](research_sources.md) (where each rule comes
from), [`calculation_methodology.md`](calculation_methodology.md) (how the figures
are worked out) and [`final_audit.md`](final_audit.md) (the 15-check audit).

## 1. Automated tests

**How:** `python manage.py test` runs 177 tests. They use Django's
`SimpleTestCase`, so no database is created.

| Test file | Tests | What it covers |
|---|---:|---|
| `test_tax.py` | 37 | UK income tax and the Personal Allowance taper; the Swiss federal tariff, Zurich cantonal and communal tax; AHV, IV, EO and ALV; the supported income range |
| `test_cost_estimator.py` | 36 | The mandatory case end to end; edited inputs; no double counting; the formula and the cost multiple; the four-section table; combined equals Year 1 plus Year 2 |
| `test_immigration.py` | 34 | Salary thresholds, fees, the part-year Immigration Health Surcharge, the Skills Charge, the timeline, visit rules, and that fees stay out of the cost table |
| `test_views.py` | 23 | Both pages through the Django test client: empty state, Load, recalculation, invalid input, the generic error path, no traceback, the disclaimer, official links, no sessions |
| `test_forms.py` | 20 | Input cleaning, rejected values, the unsupported countries, cities, nationalities and household options, date rules, range edges |
| `test_benefits.py` | 15 | Benefit classification and the £8,000 aggregate relocation limit, including the pro-rata split |
| `test_gross_up.py` | 12 | The gross-up against a closed-form answer, the residual, the iteration guard and the non-convergence error |

**Result:** 177 tests, all passing. `python manage.py check` reports no issues.

On 5 December 2026, after the last commit, the suite was run on the working tree
and again by the audit script (`scripts/final_audit.py`, check 11). Both gave 177
passing tests. The clean-installation run in section 5 was made earlier and
predates the final commit.

**Limits:** these tests check the code against the rules as recorded in the
evidence register. They cannot show that the rules themselves are right. That
depends on the sources (section 4) and on professional review (section 7).

## 2. Independent calculation

**How:** `python scripts/independent_check.py` recomputes the mandatory case
without importing the application's solver. It uses exact fractions and a
closed-form solution of the gross-up, which is possible because tax is piecewise
linear. Its result is then compared with the application.

| | Independent (£) | Application (£) | Difference (£) |
|---|---:|---:|---:|
| Year 1 employer cost | 280,707.64 | 280,707.62 | 0.02 |
| Year 2 employer cost | 260,806.82 | 260,806.80 | 0.02 |
| Combined | 541,514.46 | 541,514.42 | 0.04 |

**Result:** passes. The small differences are expected. The independent check
does not round each line to pence, while the application rounds every displayed
line so that the printed table adds up. Cost multiples agree to four decimal
places (1.8163, 1.6876, 1.7520).

**Limit:** both calculations were written by the same author from the same
reading of the rules. Agreement shows the arithmetic is right. It does not show
that an interpretation is right.

## 3. Swiss federal tariff

**How:** the test suite contains all 112 rows of the official federal tax table
for a single person (`assignment/tests/federal_rows.py`, copied from the Federal
Tax Administration source cited as CH-01) and checks the application's result
for each one, including the rule that income is cut to a multiple of CHF 100 and
the tax to a multiple of 5 Rappen.

**Result:** all 112 rows match.

**Limit:** this covers the federal tariff only. The Zurich cantonal and communal
part is tested for structure: the deduction chain, the 95% and 119% multipliers,
that the total is the sum of its three parts, that tax never falls as income
rises across the supported range, and that income outside it is refused. It has
not been compared with the official Zurich tax calculator, and the Swiss
deductions are approximations (see section 7).

## 4. Official source links

**How:** `python scripts/check_source_links.py` requests every official URL in
the evidence register and reports the HTTP status.

**Result:** on 5 December 2026, 53 of 53 URLs returned HTTP 200. The register
grew from 49 to 53 URLs after the first check on 2 December 2026, when 49 of 49
passed.

**Limit:** a 200 response shows that the page exists. It does not show that the
page still says what the register says it says. The register records what was
read and when. Figures that change, such as visa fees, thresholds and rates,
should be re-read against the live page before relying on them.

A separate script check (`scripts/final_audit.py`, check 3) confirms that every
register entry has a URL on an official domain, that every source used in code
appears in the register, and that every rule line shown on the cost page and
the immigration page carries a source link.

## 5. Clean installation

**How:** a fresh clone, a new virtual environment, `pip install -r
requirements.txt` (the only requirement is Django 5.2), then `manage.py check`,
`manage.py test`, and a live server queried with curl. The steps are in
`scripts/clean_install_check.sh`. Environment variables such as
`DJANGO_SECRET_KEY` were unset so that nothing leaked in from the developer's
shell.

**Result of the rehearsal (2 December 2026, Python 3.12.7).** It was made before
the Immigration Health Surcharge correction of 5 December, so its immigration
figures (£6,054.00, £3,165.00 and £2,889.00) no longer match the application:

- installed Django 5.2.20, asgiref 3.13.0 and sqlparse 0.6.1 with no errors;
- `manage.py check`: no issues;
- `manage.py test`: 176 tests, OK;
- `GET /` returned 200; `GET /?action=load` returned 200 and showed £280,707.62,
  £260,806.80 and £541,514.42;
- `GET /immigration/` returned 200; `GET /immigration/?action=load` returned 200
  and showed £6,054.00, £3,165.00 and £2,889.00;
- an unknown path returned 404; no page contained a traceback; the server log
  held no errors;
- the secret key file was created on first run and is ignored by git, and the
  working tree stayed clean.

**Published repository (5 December 2026, Python 3.12.7).** The check was repeated
on a fresh clone of the published repository at commit `a667938`, with
`DJANGO_SECRET_KEY` unset:

- installed Django 5.2.20, asgiref 3.13.0 and sqlparse 0.6.1;
- `manage.py check`: no issues; `manage.py test`: 177 tests, OK;
- `GET /` and `GET /immigration/` returned 200; `GET /?action=load` showed
  £541,514.42 and `GET /immigration/?action=load` showed £6,571.50 (£3,165.00
  payable by the employer, £3,406.50 set by policy);
- an unknown path returned 404, and the secret key file was created and ignored
  by git.

The 2 December run above was a local rehearsal and its immigration figures
predate the surcharge correction. To repeat the published-repository check:

```bash
scripts/clean_install_check.sh https://github.com/<owner>/<repository>.git
```

## 6. Error handling and edge cases

Run by the tests and again through the live server:

- text, blank, negative, `NaN`, `Infinity`, `1e999` and 40-digit numbers are
  rejected with a plain message beside the field;
- exchange rates outside 0.50 to 2.00 are rejected;
- salary plus bonus outside CHF 50,000 to 500,000 is rejected as outside the
  supported range;
- other countries, cities, nationalities, marital statuses and children are
  rejected as unsupported, with the word "Only" and what is supported;
- an end date that is not after the start date, and dates outside the supported
  period (6 April 2026 to 5 April 2028), are rejected;
- an unexpected exception is logged and shows one generic message. A test forces
  this and checks that no traceback reaches the page.

## 7. What was not checked

- **No professional review.** No tax adviser or immigration lawyer has reviewed
  the rules or the output. The application says so on every page.
- **Swiss tax is an approximation.** It covers a single Zurich resident with
  salary plus bonus. It does not model BVG (occupational pension), pillar 3a,
  commuting costs, church tax or other personal deductions.
- **UK 2026/27 rates are used for both years** because the brief requires it
  (decision D-01). Year 2 is therefore an estimate on current rates, not a
  forecast of the 2027/28 rules.
- **The UK National Insurance fallback is indicative.** The main scenario is
  that Swiss social security continues under a PDA1 certificate. The assignment is
  exactly 24 months, so the certificate must be confirmed.
- **No screen-reader or real-device testing.** The tests check the markup (skip
  link, labelled fields, `aria-describedby`, alert roles, a language attribute
  and a viewport tag) and the stylesheet has a narrow-screen layout and focus
  styles. Nobody has yet tried the pages with a screen reader or on a phone, and
  that is worth doing before a demonstration.
- **No load or security testing.** The application stores nothing and uses GET
  forms only. It is a planning tool, not a hardened public service.
- **The owner's research disclosure and the final submission** are the
  owner's to do. They are not part of this report. The Loom walkthrough was
  recorded on 7 December 2026 and is linked in the README.
