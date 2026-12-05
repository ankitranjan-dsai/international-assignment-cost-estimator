# Calculation methodology

This page walks through how one estimate is calculated and then follows the
mandatory test case through Year 1 with the real figures. Every number below is
what the application produces with the default settings, and it matches the
independent check in `scripts/independent_check.py`.

Rule sources are listed in [`research_sources.md`](research_sources.md). The
codes in square brackets, such as [UK-01], are the register entries.

## 1. Conventions

- All money is `Decimal`. Swiss franc amounts are converted to pounds by
  dividing by the exchange rate (GBP 1 = CHF 1.10 by default).
- The gross-up runs at full precision. Each line on the page is then rounded to
  pence (half up). Totals are sums of the rounded lines, so the printed table
  adds up.
- Year 1 is the UK tax year 2026/27 and Year 2 is 2027/28. Both are calculated
  with the 2026/27 rates, as the brief instructs [UK-01 to UK-03, D-01].

## 2. The formula

```text
Employer cost = Home Pay
              + Assignment Benefits
              + Employer-Paid Host Tax
              + Applicable Employer Charges
              − Hypothetical Deductions

Cost multiple = Employer cost ÷ Home Pay
```

The multiple is calculated for Year 1, Year 2 and the combined total, where the
combined figures are the sum of the two years.

## 3. UK income tax [UK-01, UK-02]

- Personal Allowance £12,570, reduced by £1 for every £2 of income above
  £100,000 and nil from £125,140.
- 20% on the first £37,700 of taxable income, 40% above that up to £125,140 and
  45% above £125,140.
- Adjusted net income is taken as total income, because the tool has no
  pension, Gift Aid or similar adjustments.

## 4. Hypothetical Swiss tax [CH-01 to CH-08, D-07]

The hypothetical tax is what the employee would pay as a single resident of the
City of Zurich on salary plus bonus. It has three parts.

1. **Gross income** is salary plus bonus.
2. **Employee social security** (AHV, IV, EO and ALV) is deducted, then a
   professional-costs deduction (3% of the net salary, at least CHF 2,000 and
   at most CHF 4,000) and an insurance deduction (CHF 2,900 for Zurich, CHF
   1,800 for the federal tax).
3. **Federal tax** comes from the federal tariff, applied to income rounded
   down to the CHF 100 below and with the result rounded down to 5 Rappen.
   **Cantonal tax** is the simple state tax from the Zurich tariff multiplied by
   95%. **Communal tax** is the same simple tax multiplied by 119%. There is no
   church tax.

The federal tariff was checked against all 112 rows of the official table for a
single person. BVG, pillar 3a and commuting costs are not modelled, and the
method is labelled as an approximation for salary plus bonus between CHF 50,000
and CHF 500,000 [D-11].

## 5. Swiss social security [SS-01, SW-01 to SW-04, D-04, D-08]

The primary scenario is that Swiss cover continues under a PDA1 certificate. The
legal basis is Article 14(1) of the UK-Switzerland Convention on Social Security
Coordination, in force since 1 October 2023 (sources SS-03 and SS-05): a worker
sent by a Swiss employer that normally operates in Switzerland stays in the Swiss
system if the anticipated duration of the work "does not exceed 24 months" and the
worker is not replacing another detached worker. Exactly 24 months therefore
qualifies. Four things still have to be true, and the page lists them as items to
confirm (SS-04): the Swiss institution issues the attestation (the PDA1); the
employer ordinarily does substantial business in Switzerland; the employee was
covered in Switzerland before the posting (at least one month as an indication);
and the direct relationship with the Swiss employer continues. Any extension past
24 months needs an exception agreed by both countries (Article 17). The employer
stays liable for the Swiss contributions (Article 18). Swiss cover does not remove
the UK Immigration Health Surcharge, which the Convention leaves in place
(Article 19).

| Contribution | Rate each side | Basis |
|---|---:|---|
| AHV, IV and EO | 5.3% | all of salary plus bonus |
| ALV | 1.1% | salary plus bonus up to CHF 148,200 |

The employee share is a hypothetical deduction and is counted once. The employer
share is an employer charge on salary and bonus only. They are the same amount,
so the two lines are equal, but one adds to the cost and the other reduces it.
BVG is excluded.

Under the UK fallback the tool instead shows employer Class 1 National Insurance
at 15% above the £5,000 secondary threshold and Class 1A at 15% on the benefits
that are not Class 1 earnings, with no Swiss employer charge. Employee National
Insurance is not shown. It is indicative only [RL-06, RL-07].

## 6. Benefits and the £8,000 relocation limit [RL-01 to RL-05, D-05, D-06]

| Benefit | Default treatment |
|---|---|
| Housing paid to the landlord | Taxable earnings every month. Not part of the exemption. |
| Cash relocation allowance | Taxable cash. Sits outside the £8,000 pool. |
| Moving costs | Counts towards the £8,000 limit. |
| Temporary accommodation | Counts towards the £8,000 limit. |

The £8,000 is a single limit across the items in the pool, not £8,000 each. When
the items together exceed it, the excess is shared between them in proportion to
their size and no pennies are lost in the split. Each of the three treatments can
be switched.

## 7. The gross-up [TE-01 to TE-06, D-03]

The employer pays the UK tax, and that payment is itself taxable income. If `I`
is the income before the employer's payment, the tax `T` the employer must pay
solves

```text
T = UKTax(I + T)
```

The solver starts from `T = UKTax(I)` and repeats `T = UKTax(I + T)`. It stops
when the change between rounds is no more than 0.000001 and then checks that
`T − UKTax(I + T)` is also within that tolerance. It raises a clear error if it
has not converged in 500 rounds or if the final check fails.

The page shows three amounts: the tax on `I` (initial tax), the extra tax caused
by paying the tax (tax on tax), and the total.

The official guidance covers only flat-rate gross-ups, so the iterative method is
our own design for a progressive tax with an allowance taper. A flat multiplier
would give the wrong answer here, and one of the tests shows it.

## 8. Worked example: mandatory case, Year 1

Salary CHF 150,000 and bonus CHF 20,000 at CHF 1.10.

**Home pay**

| | £ |
|---|---:|
| Salary (150,000 ÷ 1.10) | 136,363.64 |
| Bonus (20,000 ÷ 1.10) | 18,181.82 |
| **Home pay** | **154,545.46** |

**Hypothetical deductions** (worked in francs, then converted line by line)

| | CHF | £ |
|---|---:|---:|
| Swiss social security, employee share (9,010.00 + 1,630.20) | 10,640.20 | 9,672.91 |
| Federal tax (on CHF 153,500 after the rounding rule) | 7,460.55 | 6,782.32 |
| Zurich cantonal tax (95% of 11,395.58) | 10,825.80 | 9,841.64 |
| City of Zurich tax (119% of 11,395.58) | 13,560.74 | 12,327.95 |
| **Total deductions** | | **38,624.82** |

**Assignment benefits**

| | Amount £ | Taxable part £ |
|---|---:|---:|
| Housing (12 × £3,000) | 36,000.00 | 36,000.00 |
| Cash allowance (CHF 5,000 ÷ 1.10) | 4,545.45 | 4,545.45 |
| Moving | 6,000.00 | 1,200.00 |
| Temporary accommodation | 4,000.00 | 800.00 |
| **Total** | **50,545.45** | **42,545.45** |

The moving and temporary accommodation items together are £10,000, which is
£2,000 over the £8,000 limit. The excess is split in proportion: £1,200 on
moving and £800 on temporary accommodation.

**Host tax**

- Income to gross up: net home pay (154,545.46 − 38,624.82 = 115,920.64) plus
  taxable benefits 42,545.45 = **£158,466.09**.
- Initial UK tax on that income: **£57,512.74**.
- The solver converges in 32 rounds with a residual of about 0.0000002. The
  grossed-up income is about £263,034.71 and the total UK tax is
  **£104,568.62**.
- Tax on tax is therefore 104,568.62 − 57,512.74 = **£47,055.88**.
- Employer charge: Swiss employer social security **£9,672.91**.

**Employer cost**

```text
154,545.46 + 50,545.45 + 104,568.62 + 9,672.91 − 38,624.82 = 280,707.62
Cost multiple = 280,707.62 ÷ 154,545.46 = 1.8163 (shown as 1.82×)
```

Year 2 has the same home pay, deductions and Swiss charge. Its benefits are only
the £36,000 housing, because the one-off items belong to Year 1. The gross-up
starts from £151,920.64, the initial tax is £54,567.29, tax on tax is
£44,645.96 and the total UK tax is £99,213.25. The Year 2 cost is **£260,806.80**
(1.69×). Combined, the two years cost **£541,514.42** on home pay of
£309,090.92 (1.75×).

## 9. What the figures are not

- They are estimates for planning. They are not a tax return, a payroll
  calculation or advice.
- Immigration costs are not in the table. They are on the Immigration
  Assessment tab and the two totals are kept apart on purpose [D-10].
- Employment Allowance and the Apprenticeship Levy are not applied [D-09].
