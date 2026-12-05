# Research sources and evidence register

This register lists every tax and immigration rule the estimator relies on, the
official page it came from, and what we decided where the source leaves room
for judgement. Nothing in the application should show a rule that is not in
this file.

- **Retrieved:** 2 December 2026 (pages and PDFs fetched that day), except the
  entries whose date column says 5 December 2026, which were read on that day.
- **Link check:** all 53 URLs below returned HTTP 200 when re-checked on
  5 December 2026. `scripts/check_source_links.py` re-checks them on demand.
- **Official domains only:** `gov.uk`, `estv.admin.ch`, `estv2.admin.ch`,
  `bsv.admin.ch`, `ahv-iv.ch`, `fedlex.data.admin.ch`, `zh.ch`,
  `stadt-zuerich.ch`.
- **"Last updated"** is the date GOV.UK reports for the page. Swiss sources
  state their own tax period or version, shown in the notes.

Three labels are used. **Source** means the figure or rule is stated in the
page. **Reading** means we interpreted guidance to apply it to this case.
**Decision** means the sources do not settle it and we chose a documented
default (section 9).

---

## 1. UK income tax

| ID | Rule and value used | Official source | Last updated | Notes |
|----|---------------------|-----------------|--------------|-------|
| UK-01 | Personal Allowance £12,570. Allowance falls by £1 for every £2 of adjusted net income over £100,000 and is nil at £125,140. | <https://www.gov.uk/income-tax-rates> | 2024-11-07 | Source. The page shows the rates in force on the retrieval date. |
| UK-02 | Basic rate 20% up to £50,270 of income, which is £37,700 of taxable income after the standard allowance. Higher rate 40% from £50,271 to £125,140. Additional rate 45% above £125,140. | <https://www.gov.uk/income-tax-rates> | 2024-11-07 | Source. The brief tells us to use these 2026/27 rates for both assignment years. |
| UK-03 | Employer Class 1 National Insurance 15% on earnings above the £5,000 secondary threshold. Class 1A 15% on expenses and benefits. Employment Allowance £10,500. Apprenticeship Levy only where the pay bill is above £3 million. | <https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027> | 2026-12-01 | Source. We do not apply Employment Allowance or the levy (see D-09). |

## 2. Tax equalisation and gross-up

| ID | Rule and value used | Official source | Last updated | Notes |
|----|---------------------|-----------------|--------------|-------|
| TE-01 | A tax-equalised arrangement gives the employee a fixed net amount of cash and benefits while the employer meets the UK income tax on them. PAYE is worked out on the best estimate of earnings and benefits for the year, grossed up. | <https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye81740> | 2023-12-06 | Source. |
| TE-02 | HMRC publishes a helpsheet for preparing returns for tax-equalised employees. The page lists versions for 2023 to 2026. | <https://www.gov.uk/government/publications/tax-equalisation-hs212-self-assessment-helpsheet> | 2026-04-06 | Source. We cite the landing page only. |
| TE-03 | Modified PAYE and modified National Insurance apply to tax-equalised employees under an Appendix 6 agreement. | <https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye82002> and <https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye82003> | 2023-12-06 | Source. Background only; the estimator models the result, not the agreement. |
| TE-04 | HMRC's worked gross-up example uses a single flat rate (20% tax and 8% primary NIC on a £567 season ticket). | <https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye72028> | 2024-04-05 | Source for the example. **Reading:** a flat-rate shortcut cannot handle a progressive tax with an allowance taper, so we solve the gross-up iteratively (D-03). HMRC does not say this; it is our reason. |
| TE-05 | Overview of how employers apply PAYE and National Insurance to employees working abroad. | <https://www.gov.uk/guidance/paying-employees-working-abroad> | 2026-07-07 | Background. |
| TE-06 | How residence changes a mobile employee's liability to UK income tax. | <https://www.gov.uk/government/publications/globally-mobile-employees> | 2026-04-06 | Background. The brief tells us to assume UK residence in both years. |

## 3. Relocation, housing and reporting

| ID | Rule and value used | Official source | Last updated | Notes |
|----|---------------------|-----------------|--------------|-------|
| RL-01 | Qualifying relocation costs up to £8,000 are exempt from tax and National Insurance. Qualifying costs above £8,000 may have to be reported and taxed. | <https://www.gov.uk/expenses-and-benefits-relocation> | 2015-02-18 | Source. |
| RL-02 | To qualify, the employee must change main residence. For someone coming to the UK from abroad, HMRC can usually accept the change where they become UK tax resident. Costs must be incurred by the end of the tax year after the one in which the job starts. | <https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03104> | 2018-01-04 | Source. |
| RL-03 | Temporary living accommodation qualifies where the employee intends to move to permanent accommodation to complete the relocation. For an overseas posting, the accommodation the employee intends to occupy for the duration of the posting is the permanent accommodation, so providing it is not eligible. | <https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03117> | 2015-10-02 | Source. **Reading:** the first four weeks in temporary accommodation, before moving into the rented home, qualify; the monthly rent for that rented home does not (D-05, D-06). |
| RL-04 | The statutory exemption works on expenses actually incurred, so flat-rate allowances should strictly go through PAYE. HMRC may accept them as qualifying if they are reasonable and meet the other conditions listed. | <https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03139> | 2015-10-02 | Source. **Decision:** the CHF 5,000 cash allowance is taxable by default (D-05). |
| RL-05 | An employer who pays a bill that is the employee's own liability gives earnings under section 62 ITEPA 2003. This covers costs connected with living accommodation. | <https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim00580> and <https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim11521> | 2015-10-02 and 2015-12-29 | Source. **Reading:** rent paid straight to the landlord on the employee's own tenancy is taxable earnings (D-06). |
| RL-06 | For Class 1 National Insurance the £8,000 cap is ignored: qualifying removal expenses are excluded from earnings even above £8,000. Expenses that are not within the relocation exemption are earnings for Class 1 in the normal way. The £8,000 figure matters for Class 1A instead. | <https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim06120> | 2022-03-15 | Source. Only matters in the UK-NIC fallback (D-04). |
| RL-07 | Class 1A National Insurance may be due on removal benefits that do not qualify, and on a relocation package above £8,000. | <https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim16251> | 2022-06-21 | Source. Only matters in the UK-NIC fallback (D-04). |
| RL-08 | Class 1A on benefits is reported on a P11D(b) at the end of the tax year. | <https://www.gov.uk/employer-reporting-expenses-benefits> | 2025-01-10 | Source. |
| RL-09 | An employee on secondment of up to 24 months can obtain travel relief for a temporary workplace, subject to the conditions in the article. | <https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim77010> | 2015-10-02 | Source. Informational. The assignment is exactly 24 months, so the app flags that it sits at the boundary. It does not change the calculation. |

## 4. Which country's social security applies

| ID | Rule and value used | Official source | Last updated | Notes |
|----|---------------------|-----------------|--------------|-------|
| SS-01 | A person comes to the UK temporarily for up to 2 years, is employed in Switzerland by an employer that normally operates there, and the employer sent them or agreed they would work in the UK. They pay social security only in Switzerland if the Swiss institution has issued a certificate of coverage (PDA1). | <https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland> | 2024-01-17 | Source. This is the primary scenario (D-04). |
| SS-02 | The mirror-image guidance for UK workers going to the EEA or Switzerland. | <https://www.gov.uk/guidance/national-insurance-for-workers-from-the-uk-working-in-the-eea-or-switzerland> | 2024-01-17 | Background. |
| SS-03 | UK-Switzerland Convention on Social Security Coordination. **Article 14(1):** a person employed in one State for an employer that normally carries out its activities there, and sent by that employer to the other State, stays under the sending State's legislation if "the anticipated duration of such work does not exceed 24 months" and the person is not sent to replace another detached worker. **Annex 1, Article 13(1)(b) and (2):** the person must have been subject to the sending State's legislation for a prior minimum period, and the employer must ordinarily perform substantial activities (not purely internal management) in its own State. **Annex 1, Article 14 and 17(2):** the employer informs the sending State's institution, which issues an attestation (in practice the PDA1) saying which legislation applies and until when. **Article 18:** the employer keeps the contribution obligations under the legislation that applies. **Article 17:** the two States may agree exceptions, for example an extension. **Article 19:** the Convention does not stop either State charging a health fee on an application for a permit to enter, stay or work. | <https://backend.bsv.admin.ch/fileservice/sdweb-docs-prod-bsvmigch-files/files/2025/07/16/cd3cfc7d-cf63-4a29-9326-c4c11465b413.pdf> | 2026-12-05 (retrieved) | Source, read in full for these articles. The copy hosted by the Swiss Federal Social Insurance Office carries a header that it is not the official publication and is an earlier text; only the Official Compilation of Federal Law is binding. The status page (SS-05) confirms the Convention was applied provisionally from 1 Nov 2021 and entered into force on 1 Oct 2023. **Reading:** "does not exceed 24 months" includes exactly 24 months, so the 24-month case is inside the limit, not on the edge. We have not read the binding Official Compilation text. |
| SS-04 | Joint Administrative Committee advisory decision No. 02/2025 (27 Nov 2025) on how Article 14 is applied: the direct relationship with the sending employer must continue (recruitment, contract, pay, dismissal, direction of the work); the "prior minimum period" may be taken as met by at least one month under the sending State's legislation, shorter periods being judged case by case; "normally carries out its activities" is judged on registered office, administrative staff, where workers are recruited, turnover and similar criteria. | <https://assets.publishing.service.gov.uk/media/6978805bf909df76c5e71f89/JAC-advisory-decision-02-2025.pdf> | 2025-11-27 | Source, read in full. These are the conditions we list as "to confirm" next to the PDA1 scenario. |
| SS-05 | Swiss Federal Social Insurance Office: the UK-Switzerland social security agreement is provisionally applicable from 1 November 2021 and in definitive force from 1 October 2023, with the same coordination principles as the EU-Switzerland free movement agreement. | <https://www.bsv.admin.ch/en/brexit-en> | 2025-11-19 | Source, read in full. Dated by the page's "Published on" line. |

## 5. Swiss hypothetical tax

Tax period 2026, single person, Zurich city, no church tax.

| ID | Rule and value used | Official source | Notes |
|----|---------------------|-----------------|-------|
| CH-01 | Federal direct tax tariff for 2026 (single persons), published in an ESTV circular dated 11 September 2025 under the Federal Department of Finance ordinance on cold progression (SR 642.119.2). Income is truncated to the CHF 100 below it. Bands: 15,200 (0.77 per 100), 33,200 (base 138.60, 0.88), 43,500 (base 229.20, 2.64), 58,000 (base 612.00, 2.97), 76,200 (base 1,152.50, 5.94), 82,100 (base 1,502.95, 6.60), 108,900 (base 3,271.75, 8.80), 141,500 (base 6,140.55, 11.00), 185,100 (base 10,936.55, 13.20), 793,900 (base 91,298.15); 11.5% of income from 794,000. | <https://www.estv.admin.ch/dam/de/sd-web/vFK3ntWLQ4s4/2-215-D-2025-d.pdf> | Source. We rebuilt the tariff in Decimal and matched all 112 single-person rows of the official lookup table, with no mismatches (`assignment/tests/federal_rows.py`, checked by `test_every_official_row_matches`). We also compared it with the tariff printed in the federal guidance (rows for 148,200 and 190,000 agree). |
| CH-02 | Official 2026 lookup table of federal tax by income, used as the check on CH-01. | <https://www.estv.admin.ch/dam/de/sd-web/gnde9CmEsalK/dbst-tairfe-58c-2026-dfi.pdf> | Source. Verification only. |
| CH-03 | ESTV landing page for the federal tariffs. | <https://www.estv.admin.ch/de/steuertarife-zur-direkten-bundessteuer> | Background. |
| CH-04 | Federal guidance (form 2a, Steuerperiode 2026): standard professional-expense deduction of 3% of net salary, minimum CHF 2,000 and maximum CHF 4,000. Insurance premium deduction for a single person is CHF 1,800 where 2nd-pillar or pillar 3a contributions were made (CHF 2,700 where none were). | <https://www.estv.admin.ch/dam/de/sd-web/oQ0wWcDmCJTS/2a-2026-de.pdf> | Source. Used with D-07. |
| CH-05 | Zurich basic income tax tariff, valid from tax period 2026: 0% on the first CHF 7,000, then 2% on 5,000; 3% on 4,800; 4% on 8,000; 5% on 9,700; 6% on 11,200; 7% on 13,100; 8% on 17,600; 9% on 34,000; 10% on 33,700; 11% on 53,300; 12% on 69,300; 13% above 266,700. | <https://www.estv2.admin.ch/stp/kb/zh-de.pdf> | Source (section 35 StG ZH, as printed in the ESTV cantonal tax booklet). |
| CH-06 | Zurich deductions in the same booklet: other professional costs 3% of net salary, minimum CHF 2,000 and maximum CHF 4,000; insurance premiums CHF 2,900 for a single person, rising by half where the person has no 2nd-pillar or 3a contributions. | <https://www.estv2.admin.ch/stp/kb/zh-de.pdf> | Source. Used with D-07. |
| CH-07 | The cantonal tax multiplier (Staatssteuerfuss) is 95% of the simple state tax for 2026 and 2027, the same in every municipality. | <https://www.zh.ch/de/steuern-finanzen/steuern/steuerstatistiken/aktuelle-gemeinde-steuerfuesse.html> | Source. |
| CH-08 | The City of Zurich municipal multiplier (Gemeindesteuerfuss) for tax period 2026 is 119%. | <https://www.stadt-zuerich.ch/de/lebenslagen/steuern/natuerliche-personen/steuerberechnung.html> | Source. The value sits in a collapsed section of the page; we read it from the page's per-year data and the 2026 entry shows 119%. |
| CH-09 | Zurich guidance for tax period 2026, used to confirm the deduction rules and the tax period. | <https://www.zh.ch/content/dam/zhweb/bilder-dokumente/themen/steuern-finanzen/steuern/natuerlichepersonen/2026/est-wegleitungen-uj/305%20Wegleitung%20ZH%202026%20UJ%20bf.pdf> | Source. |

Zurich tax = simple state tax from CH-05 × (95% + 119%) = × 2.14.

## 6. Swiss hypothetical social security

| ID | Rule and value used | Official source | Notes |
|----|---------------------|-----------------|-------|
| SW-01 | AHV 8.7%, IV 1.4% and EO 0.5%, total 10.6%, split 5.3% employee and 5.3% employer, on the whole wage with no ceiling. Leaflet 2.01, status 1 January 2026. | <https://www.ahv-iv.ch/p/2.01.d> | Source. |
| SW-02 | Unemployment insurance (ALV) is 2.2% of wages up to CHF 148,200 a year. Since 1 January 2023 there is no ALV contribution on wages above that. The combined rate is 12.8% up to the ceiling and 10.6% above it. | <https://www.ahv-iv.ch/p/2.08.d> | Source. This leaflet is dated 1 January 2025, so the ceiling is cross-checked in SW-03 and SW-04. |
| SW-03 | Federal Unemployment Insurance Act (AVIG), version in force from 1 January 2026, for the ALV rate and ceiling. | <https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/1982/2184_2184_2184/20260101/de/pdf-a/fedlex-data-admin-ch-eli-cc-1982-2184_2184_2184-20260101-de-pdf-a.pdf> | Source. |
| SW-04 | Federal social insurance statistics 2026 give the maximum insured earnings for ALV as CHF 148,200 a year. | <https://www.bsv.admin.ch/dam/de/sd-web/BRUYfz2Acy-R/Sozialversicherungen%20der%20Schweiz%20(Taschenstatistik)%202026.pdf> | Source. |

BVG (2nd pillar) is excluded, as the brief requires.

## 7. Immigration: work route and costs

| ID | Rule and value used | Official source | Last updated | Notes |
|----|---------------------|-----------------|--------------|-------|
| IM-01 | Route: Senior or Specialist Worker (Global Business Mobility). Salary at least £52,500 or the going rate for the job, whichever is higher. Below £73,900 the person must have worked for the employer outside the UK for at least 12 months; at £73,900 or more there is no minimum time. Maximum stay 5 years in any 6 where paid under £73,900, 9 in any 10 where paid £73,900 or more. Apply up to 3 months before the start date; usual decision time 3 weeks from outside the UK. | <https://www.gov.uk/senior-specialist-worker-visa> | 2024-10-31 | Source. Eligibility is for the Home Office to decide; the app gives an indicative check only. |
| IM-02 | Application fee from outside the UK: £819 for up to 3 years, £1,618 for more than 3 years. From inside the UK: £943 and £1,865. | <https://www.gov.uk/senior-specialist-worker-visa> | 2024-10-31 | Source. The page says the standard fee ranges from £819 to £1,865. |
| IM-03 | Immigration Health Surcharge usually £1,035 per year. | <https://www.gov.uk/senior-specialist-worker-visa> and <https://www.gov.uk/healthcare-immigration-application/how-much-pay> | 2024-10-31 and 2024-11-28 | Source. The route page says "usually". |
| IM-04 | Maintenance funds of at least £1,270, unless exempt. The employer can cover the employee's first month in the UK, up to £1,270, instead. | <https://www.gov.uk/senior-specialist-worker-visa> | 2024-10-31 | Source. |
| IM-05 | Sponsor licence fee £611 for a small or charitable sponsor, £1,682 for a medium or large sponsor. Certificate of Sponsorship £525. | <https://www.gov.uk/uk-visa-sponsorship-employers> and <https://www.gov.uk/apply-sponsor-licence> | 2024-11-11 and 2020-09-29 | Source. The licence fee is a one-off for the sponsor, not a per-employee cost. |
| IM-06 | Immigration Skills Charge applies each time a CoS is assigned to a Skilled Worker or a Senior or Specialist Worker. Large sponsor: £1,320 for up to 12 months plus £660 for each further 6 months (for CoS assigned on or after 16 December 2025). Small or charitable sponsor: £480 plus £240. The sponsor must not recover the charge from the worker. | <https://www.gov.uk/government/publications/workers-and-temporary-workers-guidance-for-sponsors-part-2-sponsor-a-worker> | 2026-10-08 | Source (sponsor guidance section S5). For 24 months at the large rate: £1,320 + £660 + £660 = £2,640. |
| IM-07 | A new income tax exemption for employer-paid ISC and CoS fees applies to payments on or after 28 October 2026 for people sponsored under the Skilled Worker route. | <https://www.gov.uk/government/publications/income-tax-treatment-of-immigration-skills-charge-and-certificate-of-sponsorship-fees> | 2026-10-28 | Source. It names the Skilled Worker route only, so we do not assume it covers this route. |
| IM-08 | Priority service: £500 extra, usually a decision within 5 working days. Super priority: £1,000 extra. Both only where eligible. | <https://www.gov.uk/faster-decision-visa-settlement> | 2024-10-31 | Source. Shown as optional. |
| IM-09 | Current processing times by visa category, checked against the live service. | <https://www.gov.uk/guidance/visa-processing-times-applications-outside-the-uk> | 2026-09-09 | Source. The app uses the route page's 3 weeks as its default, not a live figure. |
| IM-10 | Fee look-up tool by country and visa type. | <https://www.gov.uk/visa-fees> | 2015-04-27 | Background. The tool is interactive, so fixed fees come from IM-02 to IM-06. |
| IM-11 | Immigration Health Surcharge for part of a year: 6 months or less from outside the UK is free, from inside the UK half the yearly cost (GBP 517.50). More than 6 months but under a year costs a full year. Visas over a year cost the yearly amount plus half for 18 months or less, and 2 full years for more than 18 months but under 2 years. | <https://www.gov.uk/healthcare-immigration-application/how-much-pay> | 2024-11-28 | Source, read in full on 2 Dec 2026. This page sets the pattern for visas up to 2 years. A 24-month certificate gives a visa of more than 2 years (certificate plus 14 days, IM-13), which the page does not spell out, so the app applies the Order's part-year rule (IM-14): 2.5 x GBP 1,035 = GBP 2,587.50, not 2 x GBP 1,035 = GBP 2,070. Corrected on 5 Dec 2026; the earlier version charged the certificate period only. |
| IM-12 | Immigration Skills Charge is paid when the sponsor assigns the certificate for a worker applying from outside the UK for 6 months or more, and is not payable for under 6 months from outside the UK. The sponsor must pay it and must not recover it, or other costs linked to the sponsorship, from the worker. | <https://www.gov.uk/government/publications/workers-and-temporary-workers-guidance-for-sponsors-part-2-sponsor-a-worker> and <https://www.gov.uk/uk-visa-sponsorship-employers> | 2026-10-08 and 2024-11-11 | Source (sponsor guidance S5.7 to S5.9). The guidance charges GBP 660 for each subsequent 6-month period stated on the certificate. It does not say how a part period is treated, so the app charges a started period in full and says so. |
| IM-13 | Permission length and timing: a Senior or Specialist Worker may stay for the time on the certificate plus 14 days, or 5 years, whichever is shorter. Priority service gives a decision within 5 working days for most visa applications; super priority by the end of the next working day after identity is proved. Both are paid on top of the application fee. | <https://www.gov.uk/senior-specialist-worker-visa> and <https://www.gov.uk/faster-decision-visa-settlement> | 2024-10-31 | Source, read on 2 Dec 2026. Whether the priority services are open for this route from outside the UK is shown on the GOV.UK page at the time of applying; the app labels them optional and unconfirmed. |
| IM-14 | Immigration (Health Charge) Order 2015, article 4. The charge is the yearly amount for each year of the leave granted, and where the leave includes part of a year: "(a) 6 months or less, the amount payable for that part is half of the specified annual amount; (b) more than 6 months, the amount payable for that part is the specified annual amount." | <https://www.legislation.gov.uk/uksi/2015/792/article/4> | 2026-12-05 (retrieved) | Source (the legislation behind IM-11). **Reading:** IM-13 says a Senior or Specialist Worker gets the certificate period plus 14 days, so a 24-month certificate gives leave of 2 years and 14 days, which is 2 full years plus a part year of 6 months or less, so 2.5 x GBP 1,035 = GBP 2,587.50. The Oxford University staff immigration guidance for the Skilled Worker route also states that the surcharge follows the length of the visa, not the dates on the certificate. The official calculator is interactive, so we could not run it; the app shows the certificate-period-only figure (GBP 2,070.00) next to the result and tells the user to check the calculator. |

## 8. Immigration: visits, passport and employer duties

| ID | Rule and value used | Official source | Last updated | Notes |
|----|---------------------|-----------------|--------------|-------|
| VI-01 | An ETA costs £20 and allows travel to the UK for up to 6 months for tourism, visiting family and friends, a business trip or short-term study. It does not allow staying longer than 6 months. | <https://www.gov.uk/eta> | 2025-05-28 | Source, fee as shown on the retrieval date. |
| VI-02 | Standard Visitor: business activities such as meetings are allowed; paid or unpaid work for a UK company is not, unless it is a permitted paid engagement. Usually up to 6 months. Visa £135 where a visa is needed. | <https://www.gov.uk/standard-visitor> | 2024-10-31 | Source. |
| VI-03 | Swiss citizens need an ETA to visit without a visa. A valid passport is required, valid for the whole stay. A national identity card is accepted in some cases. | <https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen> | 2026-05-15 | Source. The ETA does not let a Swiss citizen work; the 2-year assignment needs the work visa in IM-01. |
| VI-04 | Look-up tool for whether a visa or ETA is needed. | <https://www.gov.uk/check-uk-visa> | 2021-06-16 | Background. |
| VI-05 | HMRC guidance on PAYE, income tax and National Insurance for overseas workers who come to the UK for short periods. | <https://www.gov.uk/government/publications/help-with-short-term-business-visitors-gfc19> | 2026-08-13 | Background for the business-visit notes. |
| VI-06 | Employers must check a worker's right to work before they start. A worker on a work visa proves it with an online share code. | <https://www.gov.uk/prove-right-to-work> and <https://www.gov.uk/government/publications/right-to-work-checks-employers-guide> | 2024-10-31 and 2026-10-01 | Source. We state the duty and link the guide; we do not quote penalty amounts because we did not verify them. |

---

## 9. Design decisions

These are the choices the sources do not settle. Each one is editable or
clearly labelled in the application.

| ID | Decision | Why |
|----|----------|-----|
| D-01 | Year 1 is the UK tax year 2026/27 and Year 2 is 2027/28, both calculated with the 2026/27 rates. | The brief requires it (UK-01 to UK-03). |
| D-02 | Money is held as `Decimal` and converted CHF to GBP by dividing by the rate (GBP 1 = CHF 1.10 by default). | The brief requires it. |
| D-03 | Gross-up solves T = UKTax(I + T) by iteration, where I is net home pay after hypothetical deductions plus taxable benefits. It reports the initial tax, the tax-on-tax and the total, checks the residual, and raises a clear error if it does not converge. | A progressive tax with an allowance taper has no flat rate to gross up by (TE-04). |
| D-04 | Primary scenario: Swiss social security continues under a PDA1, so there is no UK employer NIC and no Class 1A. A fallback shows indicative UK employer NIC and Class 1A only, with employee NIC excluded, clearly labelled. 24 months is inside the limit: Article 14(1) of the UK-Switzerland Convention says the anticipated duration "does not exceed 24 months". The page still lists what must be true (PDA1 issued, Swiss employer with substantial Swiss activity, cover in Switzerland before the posting, not replacing another detached worker) and notes that any extension needs an agreed exception. | SS-01, SS-03, SS-04, SS-05. The fallback needs RL-06, RL-07 and UK-03. |
| D-05 | Year-1 items: the CHF 5,000 cash allowance is taxable earnings by default. The GBP 6,000 moving costs and GBP 4,000 temporary accommodation count towards the £8,000 limit. Each item has a switch so the user can change its treatment. | RL-04 for the flat-rate cash; RL-03 for the temporary accommodation. |
| D-06 | The GBP 3,000 monthly housing, paid directly to the landlord, is taxable earnings every month and is not part of the relocation exemption. | RL-03 and RL-05. |
| D-07 | Hypothetical Swiss tax uses salary plus bonus as gross, deducts the employee AHV/IV/EO/ALV share, uses the insurance deduction for people with 2nd-pillar or 3a contributions (CHF 1,800 federal, CHF 2,900 Zurich) and the standard professional-expense deduction, and treats these as fully used. Federal income is truncated to the CHF 100 below; Zurich income is not rounded, because we found no rounding rule in the sources. | CH-04 to CH-06. The 2nd-pillar amounts are used because a Zurich employee on this salary would normally have BVG contributions, even though BVG is excluded from the hypothetical deduction itself. |
| D-08 | The employer's share of Swiss social security (5.3% + 1.1% up to the ceiling) is charged on salary and bonus only. | SW-01, SW-02. The brief's cost formula includes applicable employer charges. |
| D-09 | We do not apply Employment Allowance or Apprenticeship Levy. | They depend on facts about the UK subsidiary that the form does not collect. |
| D-10 | Immigration costs are shown on the Immigration tab and are not added to the cost table automatically. | The brief requires it. |
| D-11 | The estimate is labelled as an approximation for a single Zurich-city resident, with a supported income range stated on the page. | The Swiss tax model is a statutory calculation, not an assessment. |

## 10. Limitations and things we did not verify

- **Test-case dates are in the past.** The brief's assignment starts on 6 April
  2026, before the retrieval date. The immigration timeline will be shown as
  an illustration and the page will say so.
- **ETA fee** is as fetched on 2 December 2026; the Home Office can change it.
- **ALV leaflet** is dated 1 January 2025. The ceiling and rate were confirmed
  against the AVIG text in force from 1 January 2026 and the 2026 federal
  statistics (SW-03, SW-04).
- **Swiss individual-taxation reform** was not reviewed. We use the 2026 tariffs
  for a single person directly from the 2026 documents above.
- **HS212 2026 sub-page** was not read in full. We cite the landing page only.
- **Right-to-work penalty amounts** were not verified, so none are stated.
- **Employer-paid visa, IHS and other immigration costs** may themselves be
  taxable benefits in some cases. This is not modelled, because those costs are
  outside the cost table by design (D-10).
- **A page the register does not use:** an ESTV deductions overview page also
  returned HTTP 200 but gave no usable figures, so it is not cited.
- This is an estimate for planning, not tax or immigration advice. Cases that
  turn on the facts, such as the tax status of individual benefits or
  eligibility for the visa route, should be confirmed with a tax adviser and
  the Home Office.
