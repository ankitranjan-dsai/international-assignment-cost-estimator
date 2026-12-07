# Final audit

This page assesses the project against the 15 assessment checks. Each check has
one of four statuses:

- **PASS**: verified, with the evidence shown.
- **FAIL**: checked and does not hold.
- **NOT YET VERIFIED**: cannot be decided yet. The reason is given.
- **OWNER ACTION REQUIRED**: only the project owner can do or confirm it.

No check is marked as passed on an assumption. The audit was first written on
2 December 2026 and refreshed on 5 December 2026 after the last code
commit (`a667938`). It is **a snapshot, not a final verdict**: only check 13
(submission, the owner's) is open. `scripts/final_audit.py` re-runs everything that a script can decide, so the
picture can be refreshed again.

## Summary

| Gates (checks 1 to 5) | Status |
|---|---|
| 1 Clean installation | Pass on the published repository (commit `a667938`, 5 December 2026). |
| 2 Immigration coverage | Pass |
| 3 Source coverage | Pass |
| 4 Repository security | Pass: 54 tracked files and 11 commits scanned on 5 December. |
| 5 Original repository | Pass |

Fourteen of the 15 checks pass (1 to 12, 14 and 15). Checks 7 and 14 passed on 7 December when the owner completed README section 23 and linked the walkthrough. Check 13, the submission itself, belongs to the owner.

## The 15 checks

| No. | Check | Status | Evidence | Where to look |
|---|---|---|---|---|
| 1 | Clean installation | **PASS** | On 5 December 2026, `scripts/clean_install_check.sh` cloned the published repository (commit `a667938`, 54 tracked files) into a new virtual environment with Python 3.12.7. `pip install -r requirements.txt` installed Django 5.2.20, asgiref 3.13.0 and sqlparse 0.6.1. `manage.py check` reported no issues and `manage.py test` ran 177 tests, all OK. A live server returned 200 for `/` and `/immigration/`, 200 for both Load buttons (showing £541,514.42 and £6,571.50) and 404 for an unknown path. The secret key file was created and is ignored by git. | `scripts/clean_install_check.sh`, [`verification_report.md`](verification_report.md) section 5, README section 7 |
| 2 | Immigration coverage | **PASS** | The Immigration Assessment tab covers the work permit (Senior or Specialist Worker route, salary threshold, fees, Immigration Health Surcharge, Skills Charge and the timeline), a passport requirement, business visits (Electronic Travel Authorisation, Standard Visitor visa and why neither allows the assignment itself), the right-to-work check and sponsor duties. The script found all of these in the live result for the mandatory case: 8 checks, 4 required costs, 4 visit rules and 3 employer duties. | `assignment/services/immigration.py`, `assignment/tests/test_immigration.py` |
| 3 | Source coverage | **PASS** | All 56 entries in the evidence register carry a URL on an official domain. Every source used in code is in the register. Every rule line on both pages carries a source link (38 lines checked in the mandatory case; the salary and bonus lines are the user's own inputs, not rules). The one exemption is the timeline line "Assignment end", which only repeats the date the user typed and states no rule. | `docs/research_sources.md`, `assignment/services/sources.py`, `assignment/services/immigration_sources.py`, `scripts/final_audit.py` |
| 4 | Repository security | **PASS** (scope below) | On 5 December, the 54 tracked files and all 11 commits were scanned for private keys, tokens, passwords and secret assignments, for forbidden files (`.env`, key files, databases, the local secret key) and for the value of the local secret key itself. Nothing was found. The Django secret key is read from the environment, or generated into `.local_secret_key`, which `.gitignore` excludes (confirmed with `git check-ignore`). With debug off the key is required. Each scheduled commit ran the secret and forbidden-file scan before it was made. The scan covers committed content only: re-run it after the latest fixes are committed. | `.gitignore`, `config/settings.py`, `scripts/final_audit.py` |
| 5 | Original repository | **PASS** | Asked of GitHub at audit time: the repository is not a fork, and its first commit is attributed to the owner's GitHub account. | `gh repo view`, run by `scripts/final_audit.py` |
| 6 | Development history | **PASS** | 11 commits on 4 different days (2, 3, 4 and 5 December 2026), each with its real timestamp; none backdated. The requirement is at least five commits across two days. | `git log`, `scripts/final_audit.py` |
| 7 | Owner-managed README requirement | **PASS** | On 7 December 2026 the owner completed README section 23 with the walkthrough link and a personal disclosure of how AI was used in the project. | `README.md` section 23 |
| 8 | Mandatory test case | **PASS** | "Load mandatory test case" fills every field with the brief's values and produces the four-section table for Year 1, Year 2 and Combined. Employer cost: £280,707.62, £260,806.80 and £541,514.42. Cost multiples: 1.82×, 1.69× and 1.75×. Every value can be edited, and Reset clears the form. | `assignment/services/reference_case.py`, `assignment/tests/test_cost_estimator.py`, [`calculation_methodology.md`](calculation_methodology.md) |
| 9 | Official sources | **PASS** | On 5 December 2026, 53 of 53 official URLs returned HTTP 200 (49 of 49 on 2 December, before the register grew). They are on gov.uk, the Swiss federal tax, social insurance and legislation sites, the AHV/IV information centre, and the Zurich canton and city sites. | `scripts/check_source_links.py`, [`verification_report.md`](verification_report.md) section 4 |
| 10 | Technology requirements | **PASS** | Python 3.12 backend with Django 5.2 LTS. The only dependency is Django. | `requirements.txt`, `config/`, `assignment/` |
| 11 | Automated testing | **PASS** | 177 tests, all passing, in seven files. | `assignment/tests/`, [`verification_report.md`](verification_report.md) section 1 |
| 12 | Error handling | **PASS** | Seven different malformed submissions (text, an exchange rate of zero, a negative bonus, a blank salary, a bad date, an unsupported number of children, an empty submission) each produced a readable message beside the field, a "need attention" summary and no traceback. An unexpected exception is logged and shows one generic message. | `assignment/forms.py`, `assignment/views.py`, `assignment/tests/test_forms.py`, `assignment/tests/test_views.py` |
| 13 | Submission deadline | **OWNER ACTION REQUIRED** | The repository and the video must be submitted before 23:59 UK time on 7 December 2026. The internal target of 20:00 on 4 December has passed. | Owner |
| 14 | Personal walkthrough | **PASS** | The owner recorded the walkthrough on Loom. On 7 December 2026 the share link returned HTTP 200 and Loom reported a length of 6 minutes 56 seconds, inside the five-to-ten-minute range. The link is in README sections 1 and 23. | [https://www.loom.com/share/21e9b815a1e648e7bd1019963abca7fc](https://www.loom.com/share/21e9b815a1e648e7bd1019963abca7fc), README sections 1 and 23 |
| 15 | Factual accuracy | **PASS** | Two kinds of evidence. First, the Swiss federal tariff is matched against all 112 rows of the official table for a single person. Second, each of 13 figures the application relies on (visa fees, the Immigration Health Surcharge, the Certificate of Sponsorship fee, the salary floor and threshold, the Skills Charge, the Electronic Travel Authorisation and visitor visa fees, and three UK tax figures) was found on an official gov.uk page that the register cites (re-run on 5 December 2026: all 13 found, 37 of 37 pages read). | `assignment/tests/federal_rows.py`, `scripts/final_audit.py --links` |

## Test results at the time of the audit

| What | Result |
|---|---|
| `python manage.py check` | No issues |
| `python manage.py test` | 177 tests, OK |
| `python scripts/independent_check.py` | Pass: within 4 pence of the application, the difference coming from rounding |
| `python scripts/check_source_links.py` | 53 of 53 URLs HTTP 200 |
| `python scripts/final_audit.py --links` (re-run 5 Dec 2026) | 10 of 14 checks PASS, including check 6; check 1 not run; 7, 13 and 14 belong to the owner |
| Clean install of the published repository (`a667938`, 5 December) | Pass: 177 tests, both pages and both Load buttons return 200 |

## Remaining issues

1. **The Windows date label was fixed** (`cost_estimator.py` no longer uses
   the `%-d` format, which fails on Windows). Windows execution has not been
   tested; the test suite has only been run on macOS.
2. **The figures are estimates for planning.** No tax adviser or immigration
   lawyer has reviewed them. The limits are listed in
   [`verification_report.md`](verification_report.md) section 7 and in the README.
3. **Accessibility has been checked in the markup and stylesheet only.** The
   pages have not been tried with a screen reader or on a phone.
4. **Fees and thresholds change.** The register records the date each was read.
   Re-read the official page before relying on a figure in a real case.

## Corrective actions

1. The walkthrough is recorded and linked, and README section 23 is complete
   (7 December 2026). The owner submits before the deadline.

## How to re-run the machine-checkable parts

```bash
python scripts/final_audit.py                 # offline checks
python scripts/final_audit.py --links         # also re-check every URL and every figure
python scripts/final_audit.py --clean-install # also clone, install and run in a new virtual environment
```

The script never changes the repository and never prints a secret.
