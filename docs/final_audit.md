# Final audit

This page assesses the project against the 15 assessment checks. Each check has
one of four statuses:

- **PASS**: verified, with the evidence shown.
- **FAIL**: checked and does not hold.
- **NOT YET VERIFIED**: cannot be decided yet. The reason is given.
- **OWNER ACTION REQUIRED**: only the project owner can do or confirm it.

No check is marked as passed on an assumption. The audit was carried out late on
2 December 2026 and is **a snapshot, not a final verdict**. Two checks (1 and 6)
depend on work that happens after this page was written. They are marked
accordingly, and `scripts/final_audit.py` re-runs everything that a script can
decide, so the picture can be refreshed after the last commit.

## Summary

| Gates (checks 1 to 5) | Status |
|---|---|
| 1 Clean installation | **Not yet verified** on the published repository. A rehearsal on the final file set passed. |
| 2 Immigration coverage | Pass |
| 3 Source coverage | Pass |
| 4 Repository security | Pass for the files and history that exist. Re-run after the last commit. |
| 5 Original repository | Pass |

Nine of checks 1 to 14 pass today (2, 3, 4, 5, 8, 9, 10, 11 and 12). Check 1 and
check 6 are expected to pass once the remaining commits are made and the
clean-install check is repeated on the published repository. That would make
eleven. Checks 7, 13 and 14 belong to the owner.

## The 15 checks

| No. | Check | Status | Evidence | Where to look |
|---|---|---|---|---|
| 1 | Clean installation | **NOT YET VERIFIED** (rehearsal passed) | In a fresh clone with a new virtual environment, `pip install -r requirements.txt` installed Django 5.2.20 and its two dependencies. `manage.py check` reported no issues, `manage.py test` ran 174 tests with no failures, and a live server returned 200 for both pages and for the Load buttons, with the mandatory-case figures on the page. That clone was a local rehearsal of the final file set, not the published repository, because the scheduled commits had not been made. The check must be repeated once the work is pushed. | `scripts/clean_install_check.sh`, [`verification_report.md`](verification_report.md) section 5, README section 7 |
| 2 | Immigration coverage | **PASS** | The Immigration Assessment tab covers the work permit (Senior or Specialist Worker route, salary threshold, fees, Immigration Health Surcharge, Skills Charge and the timeline), a passport requirement, business visits (Electronic Travel Authorisation, Standard Visitor visa and why neither allows the assignment itself), the right-to-work check and sponsor duties. The script found all of these in the live result for the mandatory case: 8 checks, 4 required costs, 4 visit rules and 3 employer duties. | `assignment/services/immigration.py`, `assignment/tests/test_immigration.py` |
| 3 | Source coverage | **PASS** | All 52 entries in the evidence register carry a URL on an official domain. Every source used in code is in the register. Every rule line on both pages carries a source link (38 lines checked in the mandatory case; the salary and bonus lines are the user's own inputs, not rules). The one exemption is the timeline line "Assignment end", which only repeats the date the user typed and states no rule. | `docs/research_sources.md`, `assignment/services/sources.py`, `assignment/services/immigration_sources.py`, `scripts/final_audit.py` |
| 4 | Repository security | **PASS** (scope below) | The 27 tracked files and 2 commits that existed when checked were scanned for private keys, tokens, passwords and secret assignments, for forbidden files (`.env`, key files, databases, the local secret key) and for the value of the local secret key itself. Nothing was found. The files due to be committed were scanned the same way, plus for personal identifiers. The Django secret key is read from the environment, or generated into `.local_secret_key`, which `.gitignore` excludes (confirmed with `git check-ignore`). With debug off the key is required. Each scheduled commit also runs the secret and forbidden-file scan before it is made. | `.gitignore`, `config/settings.py`, `scripts/final_audit.py` |
| 5 | Original repository | **PASS** | Asked of GitHub at audit time: the repository is not a fork, and its first commit is attributed to the owner's GitHub account. | `gh repo view`, run by `scripts/final_audit.py` |
| 6 | Development history | **NOT YET VERIFIED** | At the time of writing there are 2 commits, both on 2 December. Eight more commits are scheduled for 3 and 4 December, each made automatically at its own time with the real timestamp. The requirement is at least five commits across two days, so it is expected to hold once they land. No commit has been or will be backdated. | `git log`, `scripts/final_audit.py` |
| 7 | Owner-managed README requirement | **OWNER ACTION REQUIRED** | README section 23 is reserved for the owner and has been left blank on purpose. | `README.md` section 23 |
| 8 | Mandatory test case | **PASS** | "Load mandatory test case" fills every field with the brief's values and produces the four-section table for Year 1, Year 2 and Combined. Employer cost: £280,707.62, £260,806.80 and £541,514.42. Cost multiples: 1.82×, 1.69× and 1.75×. Every value can be edited, and Reset clears the form. | `assignment/services/reference_case.py`, `assignment/tests/test_cost_estimator.py`, [`calculation_methodology.md`](calculation_methodology.md) |
| 9 | Official sources | **PASS** | On 2 December 2026, 49 of 49 official URLs returned HTTP 200. They are on gov.uk, the Swiss federal tax, social insurance and legislation sites, the AHV/IV information centre, and the Zurich canton and city sites. | `scripts/check_source_links.py`, [`verification_report.md`](verification_report.md) section 4 |
| 10 | Technology requirements | **PASS** | Python 3.12 backend with Django 5.2 LTS. The only dependency is Django. | `requirements.txt`, `config/`, `assignment/` |
| 11 | Automated testing | **PASS** | 174 tests, all passing, in seven files. | `assignment/tests/`, [`verification_report.md`](verification_report.md) section 1 |
| 12 | Error handling | **PASS** | Seven different malformed submissions (text, an exchange rate of zero, a negative bonus, a blank salary, a bad date, an unsupported number of children, an empty submission) each produced a readable message beside the field, a "need attention" summary and no traceback. An unexpected exception is logged and shows one generic message. | `assignment/forms.py`, `assignment/views.py`, `assignment/tests/test_forms.py`, `assignment/tests/test_views.py` |
| 13 | Submission deadline | **OWNER ACTION REQUIRED** | The repository and the video must be submitted before 23:59 UK time on 7 December 2026. The internal target is 20:00 on 4 December. | Owner |
| 14 | Personal walkthrough | **OWNER ACTION REQUIRED** | The owner records the five-to-ten-minute walkthrough. An outline and an interview question bank have been prepared outside the repository. No video exists and the README does not claim one. | Owner |
| 15 | Factual accuracy | **PASS** | Two kinds of evidence. First, the Swiss federal tariff is matched against all 112 rows of the official table for a single person. Second, on 2 December 2026 each of 13 figures the application relies on (visa fees, the Immigration Health Surcharge, the Certificate of Sponsorship fee, the salary floor and threshold, the Skills Charge, the Electronic Travel Authorisation and visitor visa fees, and three UK tax figures) was found on an official gov.uk page that the register cites. | `assignment/tests/federal_rows.py`, `scripts/final_audit.py --links` |

## Test results at the time of the audit

| What | Result |
|---|---|
| `python manage.py check` | No issues |
| `python manage.py test` | 174 tests, OK |
| `python scripts/independent_check.py` | Pass: within 4 pence of the application, the difference coming from rounding |
| `python scripts/check_source_links.py` | 49 of 49 URLs HTTP 200 |
| `python scripts/final_audit.py --links` | 8 checks verified as PASS; check 1 not run; check 6 not yet passing; 7, 13 and 14 belong to the owner |
| Clean install (rehearsal) | Pass |

## Remaining issues

1. **Check 1 has not been run on the published repository.** The rehearsal passed
   but is not the same thing.
2. **Check 6 depends on commits not yet made.**
3. **The figures are estimates for planning.** No tax adviser or immigration
   lawyer has reviewed them. The limits are listed in
   [`verification_report.md`](verification_report.md) section 7 and in the README.
4. **Accessibility has been checked in the markup and stylesheet only.** The
   pages have not been tried with a screen reader or on a phone.
5. **Fees and thresholds change.** The register records the date each was read.
   Re-read the official page before relying on a figure in a real case.

## Corrective actions

1. After the last commit is made and pushed, run
   `scripts/clean_install_check.sh <repository URL>` and record the result.
2. Run `python scripts/final_audit.py --links --clean-install` and update this
   page with the final statuses for checks 1 and 6.
3. The owner completes README section 23, records the walkthrough, adds its link
   to the README and submits before the deadline.

## How to re-run the machine-checkable parts

```bash
python scripts/final_audit.py                 # offline checks
python scripts/final_audit.py --links         # also re-check every URL and every figure
python scripts/final_audit.py --clean-install # also clone, install and run in a new virtual environment
```

The script never changes the repository and never prints a secret.
