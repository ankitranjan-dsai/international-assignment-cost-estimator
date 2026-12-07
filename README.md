# International Assignment Cost Estimator

A Django web application that estimates what a two-year assignment costs the
employer when a Swiss company sends an employee from Zurich to its UK
subsidiary in London, and what the immigration side of that move involves.

It has two tabs:

1. **Assignment Cost Estimate**: the employer cost for Year 1, Year 2 and the
   two years combined, using tax equalisation.
2. **Immigration Assessment**: the visa route, the checks to confirm, the fees,
   a timeline and the rules for visits, passports and right to work.

Every tax and immigration rule shown links to an official source. The full
evidence is in [`docs/research_sources.md`](docs/research_sources.md).

---

## 1. Project overview

The estimator answers one question for an HR or reward team: *if we keep this
employee no worse off than they were in Zurich, what will the assignment cost
us each year, and as a multiple of their home pay?*

It does this for one supported scenario: a Swiss national, single, with no
children, moving from Zurich to London for exactly two UK tax years
(6 April 2026 to 5 April 2028). Everything the user can sensibly change is
editable, and a **Load mandatory test case** button fills in the standard
example and calculates it in one step.

**Walkthrough video:** [Loom walkthrough (about 7 minutes)](https://www.loom.com/share/21e9b815a1e648e7bd1019963abca7fc)

## 2. Business problem

When an employee works abroad, the employer usually promises they will not be
worse off for the move. In tax equalisation the employee is charged only the
tax they would have paid at home (the *hypothetical* tax) and the employer pays
the real host-country tax. That makes the real cost hard to see:

- the employer pays UK tax on salary, bonus and taxable benefits;
- the UK tax the employer pays is itself taxable income for the employee, so
  there is tax on tax;
- relocation and housing benefits are taxed in different ways;
- the employee's Swiss tax and social security are deducted again at the end.

Finance teams need a defensible number before approving an assignment, and
mobility teams need to know whether the visa route works and what it costs.

## 3. Features

- Two-year employer cost with Year 1, Year 2 and Combined columns.
- A cost table in four sections: Home Pay, Assignment Benefits, Host Tax and
  Employer Charges, and Deductions.
- Cost multiple (employer cost divided by home pay) for each year and combined.
- Each benefit marked taxable, exempt or part exempt, with the £8,000
  relocation exemption applied as one aggregate limit.
- A real iterative gross-up with a convergence check, not a flat multiplier.
- Hypothetical Swiss tax (federal, Zurich canton and City of Zurich) and Swiss
  social security (AHV, IV, EO, ALV) that respond to the salary and bonus.
- A reasoned choice of which country's social security applies, with an
  indicative UK National Insurance fallback you can switch on.
- Immigration assessment for the Global Business Mobility Senior or Specialist
  Worker route: eligibility checks, itemised fees, a timeline, visits, passport
  and right-to-work notes.
- Official source links beside every rule.
- Clear messages for bad input, and no raw error pages.
- A responsive, keyboard-friendly layout with a skip link and labelled fields.

## 4. Technology stack

| Part | Choice |
|---|---|
| Language | Python 3.10 to 3.13 (developed on 3.12) |
| Framework | Django 5.2 LTS, server-rendered templates |
| Arithmetic | Python `decimal.Decimal` throughout |
| Styling | One plain CSS file, no framework, no external fonts |
| Tests | Django's test runner (`SimpleTestCase`) |
| Database | None |
| Dependencies | `Django` only (see `requirements.txt`) |

## 5. Application architecture

```text
config/                  Django project settings and URL root
assignment/
  views.py, urls.py      the two pages
  forms.py               input cleaning and supported-range limits
  services/              all calculation and rule logic, plain Python
    currency.py            CHF to GBP, rounding
    uk_tax.py              UK income tax 2026/27
    swiss_tax.py           hypothetical Swiss tax
    social_security.py     AHV/IV/EO/ALV and the UK NIC fallback
    benefits.py            benefit classification, £8,000 limit
    gross_up.py            iterative gross-up solver
    cost_estimator.py      the two-year cost table
    immigration.py         the immigration assessment
  templates/, static/    pages and stylesheet
  tests/                 automated tests
docs/                    evidence register, architecture, methodology, verification
scripts/                 source-link checker and an independent calculation check
```

The services contain no Django code, so they can be tested and checked on
their own. More detail is in [`docs/architecture.md`](docs/architecture.md).

## 6. Prerequisites

- Python 3.10 or newer (3.12 recommended) with `venv` and `pip`.
- Git.
- A web browser.
- Internet access only to install Django and, optionally, to re-check the
  source links. The application itself works offline once installed.

## 7. Installation instructions

```bash
git clone https://github.com/ankitranjan-dsai/international-assignment-cost-estimator.git
cd international-assignment-cost-estimator
```

The repository is private while the project is under review, so you need to be
signed in to GitHub with access to it. No other local setup is required.

## 8. Virtual environment setup

macOS and Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

## 9. Dependency installation

```bash
python -m pip install -r requirements.txt
```

This installs Django 5.2 and its own small dependencies. Nothing else is
needed.

## 10. Environment configuration

The defaults work for local use, so you do not have to set anything.

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_DEBUG` | on | Set to `0` for any shared or production-like run. |
| `DJANGO_SECRET_KEY` | generated | Required when `DJANGO_DEBUG` is off. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1],testserver` | Comma-separated host names. |

With debug on and no key set, the first run writes a random key to
`.local_secret_key`, which Git ignores. No secret is stored in the repository.

## 11. Database setup

None. The application has no models, migrations or sessions, and it never
writes data. There is no `migrate` step.

## 12. Application startup instructions

```bash
python manage.py runserver
```

Open <http://127.0.0.1:8000/>. The **Immigration Assessment** tab is at
<http://127.0.0.1:8000/immigration/>.

## 13. Mandatory test-case instructions

1. Start the app and open the **Assignment Cost Estimate** tab.
2. Press **Load mandatory test case**. The form fills in and the estimate runs
   with no code changes.
3. Edit any value and press **Calculate** to see it recalculate.
4. Press **Reset** to return to the empty starting state.
5. Open **Immigration Assessment** and press **Load mandatory test case** there
   too.

The test case is: Switzerland (Zurich) to the UK (London); Swiss national;
single; no children; 3 years with the employer; assignment 6 April 2026 to
5 April 2028; salary CHF 150,000; bonus CHF 20,000; housing £3,000 a month paid
to the landlord; Year 1 only: CHF 5,000 cash relocation allowance, £6,000
moving and £4,000 temporary accommodation; GBP 1 = CHF 1.10.

Expected employer cost with the default settings:

| | Year 1 | Year 2 | Combined |
|---|---:|---:|---:|
| Total employer cost | £280,707.62 | £260,806.80 | £541,514.42 |
| Cost multiple | 1.82× | 1.69× | 1.75× |

Both years use the UK 2026/27 rates, as the brief instructs. The year-by-year
workings are shown on the page.

## 14. Automated test instructions

```bash
python manage.py check
python manage.py test
```

The suite runs in a few seconds and ends with `OK`. It covers the UK and Swiss
tax rules (including every row of the official federal tax table for a single
person), the gross-up solver and its failure cases, the £8,000 limit, the
two-year mandatory case, the immigration fees, form validation and both pages
through Django's test client.

A separate script recomputes the mandatory case with exact fractions and a
closed-form solution, without using the app's gross-up, and compares the two:

```bash
python scripts/independent_check.py
```

To re-check that every official source link still responds (needs internet):

```bash
python scripts/check_source_links.py
```

## 15. Financial calculation methodology

For each UK tax year:

```text
Employer cost = Home Pay
              + Assignment Benefits
              + Employer-Paid Host Tax
              + Applicable Employer Charges
              − Hypothetical Deductions
```

- **Home Pay** is base salary plus bonus, converted at CHF ÷ rate.
- **Assignment Benefits** are housing (recurring) and the Year 1 items.
- **Host Tax** is the UK income tax the employer pays, including tax on tax.
- **Employer Charges** are the Swiss employer social security under the primary
  scenario.
- **Hypothetical Deductions** are the Swiss federal, cantonal and communal tax
  and the employee's Swiss social security that the employee would have borne
  at home.

The **cost multiple** is employer cost divided by home pay. Money is `Decimal`.
The gross-up runs at full precision; each displayed line is then rounded to
pence, and totals are sums of the rounded lines. More detail is in
[`docs/calculation_methodology.md`](docs/calculation_methodology.md).

## 16. Tax equalisation explanation

Under tax equalisation the employee pays only the hypothetical Swiss tax. The
employer pays the real UK tax. The employer therefore:

1. pays the UK tax bill;
2. keeps the hypothetical tax the employee would have paid at home, which is
   why the deductions section **reduces** the cost.

The UK tax paid by the employer is itself a taxable benefit to the employee,
which raises the UK tax again. That is the "tax on tax" shown on its own line.

## 17. Iterative gross-up explanation

The employer pays tax `T` on income `I`, and `T` is itself taxable, so the true
tax solves `T = UKTax(I + T)`. UK tax is progressive and the Personal Allowance
is withdrawn between £100,000 and £125,140, so no single flat rate gives the
right answer. The solver starts from `T = UKTax(I)` and repeats
`T = UKTax(I + T)` until the change is below a tolerance of one millionth of a
pound. It stops with a clear error if it has not converged after 500 rounds or
if the final check `T − UKTax(I + T)` is not close to zero.

The page reports the initial tax, the tax on tax and the total separately. In
the mandatory case Year 1 converges in 32 rounds.

## 18. Social security methodology

The primary scenario is that **Swiss social security continues** under a PDA1
certificate, so there is no UK employer National Insurance and no Class 1A on
the benefits. The basis is Article 14(1) of the UK-Switzerland social security
Convention: work expected to last "no more than 24 months" for a Swiss employer
that normally operates in Switzerland. Exactly 24 months is inside that limit.
The page still asks the user to confirm that the PDA1 is issued, that the
employer has substantial Swiss activity, that the employee was covered in
Switzerland beforehand and is not replacing another posted worker, and that no
extension past 24 months is needed (sources SS-03 to SS-05).

Under that scenario the model uses:

- AHV, IV and EO: 5.3% on each side, with no ceiling;
- ALV: 1.1% on each side, on pay up to CHF 148,200;
- BVG (the second pillar) is not included.

An **indicative UK fallback** is available as a switch. It shows employer
Class 1 National Insurance at 15% above the £5,000 secondary threshold and
Class 1A at 15% on the benefits that are not Class 1 earnings. It does not
include employee National Insurance. Employment Allowance and the Apprenticeship
Levy are not applied.

## 19. Immigration assessment methodology

The route assessed is **Global Business Mobility: Senior or Specialist Worker**.

- **Eligibility.** The tool checks the salary against the £52,500 minimum (or
  the occupation's going rate), the £73,900 threshold that decides whether 12
  months with the employer are needed, the maximum stay (5 years in 6 below the
  threshold, 9 in 10 at or above it), sponsor licence, maintenance funds,
  passport and timing. Each check is marked met, to confirm, not met or for
  information.
- **Fees.** Visa £819 for up to three years from outside the UK (£1,618
  above); Immigration Health Surcharge £1,035 a year, worked out on the visa length (the
  certificate period plus 14 days) with the part-year rule of the Health Charge
  Order, so £2,587.50 for 24 months;
  Certificate of Sponsorship £525; Immigration Skills Charge by sponsor size and
  length. Optional items (sponsor licence, priority services) are listed but
  not counted in the totals.
- **Timeline.** The earliest and latest dates to apply, start and end dates,
  and the latest end of permission. The test case lies in the past, so the page
  shows the timeline as an illustration and says so.
- **Visits.** A Swiss citizen visiting the UK uses an Electronic Travel
  Authorisation (£20). Business meetings are allowed; working is not. The
  passport should be valid for the whole stay.
- **Right to work.** The employer checks by share code.

Immigration costs are shown on this tab only. They are **not** added to the cost
table (decision D-10).

## 20. Official sources

Every rule links to an official page. The register lists each URL, what it says,
the date it was retrieved and whether the point is stated in the source, our
reading of it, or a design decision. Official domains used: `gov.uk`,
`estv.admin.ch`, `estv2.admin.ch`, `bsv.admin.ch`, `ahv-iv.ch`,
`fedlex.data.admin.ch`, `zh.ch` and `stadt-zuerich.ch`.

See [`docs/research_sources.md`](docs/research_sources.md). All 53 URLs returned
HTTP 200 when checked on 5 December 2026. `scripts/check_source_links.py`
repeats the check.

## 21. Material assumptions

- Both years use the **2026/27** UK rates, as the brief requires.
- The employee is UK tax resident in both years and Swiss residence ends.
- The hypothetical Swiss tax is for a single resident of the City of Zurich,
  without church tax. Professional costs use the standard deduction and the
  insurance deduction is taken in full.
- The Swiss tax method is an approximation, supported for salary plus bonus
  between CHF 50,000 and CHF 500,000.
- The CHF 5,000 cash allowance is taxable. Moving and temporary accommodation
  count towards the £8,000 relocation limit. Each has a switch.
- Rent paid to the landlord is taxable earnings and is not exempt.
- The exchange rate is fixed for both years.
- Immigration fees are excluded from the cost table.

All design decisions are listed in the register (D-01 to D-11).

## 22. Known limitations

- It covers one route: Switzerland (Zurich) to the UK (London), a single Swiss
  national, two UK tax years from 6 April 2026.
- The hypothetical Swiss tax is a statutory calculation for a standard case, not
  a tax assessment. BVG, pillar 3a and commuting costs are not modelled.
- The primary social security scenario relies on a PDA1 being issued for a
  24-month posting, which the Convention allows, and on the conditions listed in
  section 18 being met. We read the Convention text hosted by the Swiss Federal
  Social Insurance Office, not the binding Official Compilation.
- The Immigration Health Surcharge is worked out on the certificate period plus
  14 days under the Health Charge Order. The official calculator is interactive
  and was not run, so the page also shows the lower figure for the certificate
  period alone (£2,070.00) and tells the user to check the calculator.
- The UK fallback is indicative and leaves out employee National Insurance.
- Immigration costs that an employer pays may themselves be taxable benefits in
  some cases. That is not modelled.
- Immigration Skills Charge periods are charged in full for each started
  period. This is our reading and should be checked with the Home Office.
- Rates and fees change. The register records the date each was checked.
- The tool gives planning estimates, not tax, legal or immigration advice.

The full list, including items we did not verify, is in section 10 of the
register.

## 23. Project owner information

**Walkthrough video:** [Loom walkthrough (about 7 minutes)](https://www.loom.com/share/21e9b815a1e648e7bd1019963abca7fc)

### Use of AI

I used Claude Code to support this project. This included researching tax and
immigration rules, generating and revising substantial portions of the
application, identifying coding mistakes, and getting explanations of why
errors occurred and how to address them.

Django was new to me, so I also used AI to learn about the framework and
understand how its views, forms, templates and calculation services fit
together. I used AI assistance to prepare and refine the script and visual
presentation for my Loom walkthrough.

My use of AI therefore extended beyond research into implementation, debugging
and presentation preparation. I acknowledge that this exceeds the assessment’s
research-only AI rule, and I am disclosing it so the extent of assistance is
clear.

---

## Further reading

- [`docs/architecture.md`](docs/architecture.md): how the code is organised.
- [`docs/calculation_methodology.md`](docs/calculation_methodology.md): the
  calculation step by step, with the mandatory-case figures.
- [`docs/research_sources.md`](docs/research_sources.md): the evidence register.
- [`docs/verification_report.md`](docs/verification_report.md): what was tested
  and how.
