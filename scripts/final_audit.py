"""Re-run the parts of the final audit that a script can honestly check.

Usage, from the project root:

    python scripts/final_audit.py              # everything except the network check
    python scripts/final_audit.py --links      # also re-check every official URL and
                                               # that each figure appears on its page
    python scripts/final_audit.py --skip-tests # skip the full test run
    python scripts/final_audit.py --clean-install
                                               # clone, install and run in a new
                                               # virtual environment (needs network)

Each of the 15 checks prints one of four statuses:

    PASS                   the script verified it just now
    FAIL                   the script verified it and it does not hold
    NOT YET VERIFIED       the script could not decide (for example, no network)
    OWNER ACTION REQUIRED  only the project owner can do or confirm it

The script never changes the repository. Checks 7, 13 and 14 belong to the
owner. Check 1 is only verified when --clean-install is given, because it
installs packages from the internet. It tests committed content only, as a
clone does.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

PASS, FAIL, UNVERIFIED, OWNER = "PASS", "FAIL", "NOT YET VERIFIED", "OWNER ACTION REQUIRED"
RESULTS: list[tuple[int, str, str, str]] = []

# Timeline lines that only repeat a date the user typed in. They state no rule, so
# they carry no source. Listed here so the exemption is visible, not silent.
INPUT_ONLY_TIMELINE = {"Assignment end"}

OFFICIAL_DOMAINS = (
    "gov.uk", "estv.admin.ch", "estv2.admin.ch", "bsv.admin.ch", "ahv-iv.ch",
    "fedlex.data.admin.ch", "zh.ch", "stadt-zuerich.ch",
)

SECRET_PATTERNS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"\bghp_[A-Za-z0-9]{30,}",
    r"\bgithub_pat_[A-Za-z0-9_]{30,}",
    r"\bAKIA[0-9A-Z]{16}\b",
    r"\bsk-[A-Za-z0-9]{20,}",
    r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    r"SECRET_KEY\s*=\s*['\"][^'\"]{20,}['\"]",
    r"(api[_-]?key|token|passw(or)?d)\s*[:=]\s*['\"][A-Za-z0-9+/_=-]{16,}['\"]",
]
FORBIDDEN_FILES = re.compile(r"(^|/)(\.env[^/]*|\.local_secret_key|[^/]*\.pem|[^/]*\.key|[^/]*\.sqlite3)$")


def record(number: int, name: str, status: str, evidence: str) -> None:
    RESULTS.append((number, name, status, evidence))


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def setup_django() -> None:
    import django
    django.setup()


# ----------------------------------------------------------------- individual checks

def check_1_clean_install(run: bool) -> None:
    if not run:
        return record(1, "Clean installation", UNVERIFIED,
                      "not run: it installs packages from the internet. Re-run with --clean-install "
                      "or scripts/clean_install_check.sh")
    script = ROOT / "scripts" / "clean_install_check.sh"
    done = subprocess.run(["bash", str(script), str(ROOT), "8771"], capture_output=True, text=True)
    lines = done.stdout.strip().splitlines()
    ran = next((l for l in lines if l.startswith("Ran ")), "no test count")
    commit = next((l for l in lines if l.startswith("cloned commit")), "no commit line")
    record(1, "Clean installation", PASS if done.returncode == 0 else FAIL,
           f"{commit}; {ran}; exit code {done.returncode}")


def check_2_immigration_coverage() -> None:
    from assignment.services.immigration import assess
    from assignment.services.reference_case import reference_inputs
    from assignment.forms import ImmigrationForm
    from assignment.services.reference_case import reference_form_data

    form = ImmigrationForm(reference_form_data())
    if not form.is_valid():
        return record(2, "Immigration coverage", FAIL, f"reference form invalid: {form.errors}")
    result = assess(form.to_inputs())
    keys = {c.key for c in result.checks}
    visit_keys = {v.key for v in result.visits}
    duty_keys = {d.key for d in result.employer_duties}
    needs = {
        "work permit (route and salary)": {"route", "salary"} <= keys,
        "passport": "passport" in keys,
        "business visa / visitor rules": {"eta", "standard_visitor", "work_not_visit"} <= visit_keys,
        "right to work": "right_to_work" in duty_keys,
    }
    missing = [k for k, ok in needs.items() if not ok]
    record(2, "Immigration coverage", FAIL if missing else PASS,
           ("missing: " + ", ".join(missing)) if missing else
           f"{len(result.checks)} checks, {len(result.required_costs)} required costs, "
           f"{len(result.visits)} visit rules, {len(result.employer_duties)} employer duties")


def register_text() -> str:
    return (ROOT / "docs" / "research_sources.md").read_text(encoding="utf-8")


def check_3_source_coverage() -> None:
    from assignment.services.cost_estimator import estimate
    from assignment.services.immigration import assess
    from assignment.services.immigration_sources import IMMIGRATION_SOURCES
    from assignment.services.reference_case import reference_inputs
    from assignment.services.sources import SOURCES
    from assignment.forms import ImmigrationForm
    from assignment.services.reference_case import reference_form_data

    text = register_text()
    problems: list[str] = []

    rows = re.findall(r"^\| ((?:UK|TE|RL|SS|CH|SW|IM|VI)-\d\d) \|(.*)$", text, flags=re.M)
    row_ids = {r[0] for r in rows}
    for source_id, rest in rows:
        urls = re.findall(r"<(https?://[^>\s]+)>", rest)
        if not urls:
            problems.append(f"{source_id} has no URL")
        for url in urls:
            host = re.sub(r"^https?://([^/]+).*$", r"\1", url).lower()
            if not any(host == d or host.endswith("." + d) for d in OFFICIAL_DOMAINS):
                problems.append(f"{source_id} URL not on an official domain: {url}")

    for source_id in list(SOURCES) + list(IMMIGRATION_SOURCES):
        if source_id not in row_ids:
            problems.append(f"{source_id} is used in code but not in the register")

    estimate_result = estimate(reference_inputs())
    unsourced = 0
    lines = 0
    for section in estimate_result.sections:
        if section.key == "home_pay":
            continue  # salary and bonus are user inputs, not rules
        for line in section.lines:
            lines += 1
            if not line.sources:
                unsourced += 1
                problems.append(f"cost line without a source: {line.label}")

    form = ImmigrationForm(reference_form_data())
    form.is_valid()
    assessment = assess(form.to_inputs())
    groups = {
        "check": assessment.checks, "required cost": assessment.required_costs,
        "optional cost": assessment.optional_costs, "timeline step": assessment.timeline,
        "visit rule": assessment.visits, "employer duty": assessment.employer_duties,
    }
    exempt = 0
    for name, items in groups.items():
        for item in items:
            if name == "timeline step" and item.label in INPUT_ONLY_TIMELINE:
                exempt += 1
                continue
            lines += 1
            if not getattr(item, "sources", ()):
                problems.append(f"{name} without a source: {getattr(item, 'label', item)}")

    record(3, "Source coverage", FAIL if problems else PASS,
           "; ".join(problems[:5]) + (f" (+{len(problems) - 5} more)" if len(problems) > 5 else "")
           if problems else f"{len(row_ids)} register entries, all with official URLs; "
                            f"{lines} result lines checked, each carries a source "
                            f"({exempt} input-only timeline line exempt)")


def tracked_files() -> list[str]:
    out = git("ls-files")
    return out.stdout.split() if out.returncode == 0 else []


def check_4_security() -> None:
    if git("rev-parse", "--git-dir").returncode != 0:
        return record(4, "Repository security", UNVERIFIED, "not a git repository")
    problems: list[str] = []
    for path in tracked_files():
        if FORBIDDEN_FILES.search(path):
            problems.append(f"forbidden file tracked: {path}")
    history_files = git("log", "--all", "--name-only", "--pretty=format:").stdout.split()
    for path in set(history_files):
        if FORBIDDEN_FILES.search(path):
            problems.append(f"forbidden file in history: {path}")

    revisions = git("rev-list", "--all").stdout.split()
    patterns = list(SECRET_PATTERNS)
    key_file = ROOT / ".local_secret_key"
    if key_file.exists():
        value = key_file.read_text(encoding="utf-8").strip()
        if value:
            patterns.append(re.escape(value))
    if revisions:
        for pattern in patterns:
            hit = git("grep", "-I", "-n", "-i", "-E", pattern, *revisions)
            if hit.returncode == 0:
                first = hit.stdout.splitlines()[0][:120]
                problems.append(f"pattern {pattern[:30]!r} matched: {first}")
    record(4, "Repository security", FAIL if problems else PASS,
           "; ".join(problems[:4]) if problems else
           f"{len(tracked_files())} tracked files and {len(revisions)} commits scanned for keys, "
           "tokens, passwords, forbidden files and the local secret key; nothing found")


def check_5_original_repo() -> None:
    if git("rev-parse", "--git-dir").returncode != 0:
        return record(5, "Original repository", UNVERIFIED, "not a git repository")
    remote = git("remote", "get-url", "origin").stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", remote)
    first = git("rev-list", "--max-parents=0", "HEAD").stdout.split()
    if not match or not first:
        return record(5, "Original repository", UNVERIFIED, "no GitHub remote or no commits")
    owner, repo = match.groups()
    if not shutil.which("gh"):
        return record(5, "Original repository", UNVERIFIED, "GitHub CLI not available to ask GitHub")
    info = subprocess.run(["gh", "repo", "view", f"{owner}/{repo}", "--json", "isFork,owner"],
                          capture_output=True, text=True)
    if info.returncode != 0:
        return record(5, "Original repository", UNVERIFIED, "could not read the repository from GitHub")
    import json
    data = json.loads(info.stdout)
    author = subprocess.run(["gh", "api", f"repos/{owner}/{repo}/commits/{first[0]}", "--jq", ".author.login"],
                            capture_output=True, text=True)
    login = author.stdout.strip() if author.returncode == 0 else ""
    ok = (not data["isFork"]) and login.lower() == owner.lower()
    record(5, "Original repository", PASS if ok else FAIL,
           f"{owner}/{repo}: isFork={data['isFork']}; first commit {first[0][:7]} is attributed to "
           f"GitHub user '{login or 'unknown'}'")


def check_6_history() -> None:
    if git("rev-parse", "--git-dir").returncode != 0:
        return record(6, "Development history", UNVERIFIED, "not a git repository")
    out = git("log", "--format=%ad", "--date=short").stdout.split()
    days = sorted(set(out))
    ok = len(out) >= 5 and len(days) >= 2
    record(6, "Development history", PASS if ok else FAIL,
           f"{len(out)} commits on {len(days)} different days ({', '.join(days)})")


def check_8_mandatory_case() -> None:
    from assignment.services.cost_estimator import estimate
    from assignment.services.reference_case import reference_inputs

    result = estimate(reference_inputs())
    expected = (Decimal("280707.62"), Decimal("260806.80"), Decimal("541514.42"))
    titles = [s.title for s in result.sections]
    ok = result.employer_cost == expected and titles == [
        "Home Pay", "Assignment Benefits", "Host Tax and Employer Charges", "Deductions"]
    record(8, "Mandatory test case", PASS if ok else FAIL,
           f"employer cost Year 1 {result.employer_cost[0]}, Year 2 {result.employer_cost[1]}, "
           f"combined {result.employer_cost[2]}; sections {titles}")


def check_9_links(run_network: bool) -> None:
    if not run_network:
        return record(9, "Official sources", UNVERIFIED,
                      "official-domain rule verified in check 3; links not fetched this run "
                      "(re-run with --links). Last full fetch: 49 URLs, all HTTP 200, 2 December 2026")
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_source_links.py")],
                          capture_output=True, text=True, cwd=ROOT)
    tail = done.stdout.strip().splitlines()[-1] if done.stdout.strip() else done.stderr.strip()[-120:]
    record(9, "Official sources", PASS if done.returncode == 0 else FAIL, tail)


def check_10_technology() -> None:
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    import django
    ok = re.search(r"^Django", requirements, flags=re.M) is not None
    record(10, "Technology requirements", PASS if ok else FAIL,
           f"Python {sys.version.split()[0]}, Django {django.get_version()}, requirements.txt lists Django")


def check_11_tests(skip: bool) -> None:
    if skip:
        return record(11, "Automated testing", UNVERIFIED, "skipped with --skip-tests")
    done = subprocess.run([sys.executable, "manage.py", "test"], cwd=ROOT, capture_output=True, text=True)
    output = (done.stderr + done.stdout)
    ran = re.search(r"Ran (\d+) tests?", output)
    record(11, "Automated testing", PASS if done.returncode == 0 else FAIL,
           f"{ran.group(0) if ran else 'no test count'}; exit code {done.returncode}")


def check_12_error_handling() -> None:
    from django.test import Client
    from assignment.services.reference_case import reference_form_data

    client = Client()
    bad_inputs = [{"salary_chf": "abc"}, {"fx_rate": "0"}, {"bonus_chf": "-5"}, {"salary_chf": ""},
                  {"start_date": "not a date"}, {"children": "3"}]
    problems = []
    for bad in bad_inputs:
        for path in ("/",):
            data = {**reference_form_data(), "action": "calculate", **bad}
            response = client.get(path, data)
            body = response.content.decode()
            if response.status_code != 200 or "Traceback" in body or "need attention" not in body:
                problems.append(f"{bad} -> {response.status_code}")
    empty = client.get("/", {"action": "calculate"})
    if empty.status_code != 200 or "need attention" not in empty.content.decode():
        problems.append("empty submission")
    record(12, "Error handling", FAIL if problems else PASS,
           "; ".join(problems) if problems else
           f"{len(bad_inputs) + 1} malformed submissions each returned a readable message and no traceback")


# Figures the application uses, and the text that must appear on an official page
# in the register for the figure to count as agreeing with its source.
FIGURES = {
    "visa fee, 3 years or less": "£819",
    "visa fee, over 3 years": "£1,618",
    "Immigration Health Surcharge per year": "£1,035",
    "Certificate of Sponsorship": "£525",
    "general minimum salary": "52,500",
    "higher salary threshold": "73,900",
    "Skills Charge, large sponsor": "1,320",
    "Skills Charge, per further 6 months": "660",
    "Electronic Travel Authorisation": "£20",
    "Standard Visitor visa": "£135",
    "UK Personal Allowance": "12,570",
    "UK additional-rate threshold": "125,140",
    "UK basic-rate band": "37,700",
}


def check_15_factual_accuracy(run_network: bool) -> None:
    """A figure the application uses must appear on the official page that is cited for it."""
    if not run_network:
        return record(15, "Factual accuracy", UNVERIFIED,
                      "needs the official pages; re-run with --links. The federal tax tariff is matched "
                      "against all 112 rows of the official table by the test suite (check 11)")
    import urllib.request

    urls = sorted(set(re.findall(r"<(https://(?:www\.)?gov\.uk/[^>\s]+)>", register_text())))
    pages: dict[str, str] = {}
    unreadable = []
    for url in urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (final audit script)"})
            with urllib.request.urlopen(request, timeout=40) as response:
                pages[url] = response.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 - any failure means "could not read"
            unreadable.append(url)
    missing = [name for name, token in FIGURES.items() if not any(token in body for body in pages.values())]
    if unreadable and not pages:
        return record(15, "Factual accuracy", UNVERIFIED, "could not read any official page (no network?)")
    status = FAIL if missing else PASS
    record(15, "Factual accuracy", status,
           ("not found on any cited official page: " + ", ".join(missing)) if missing else
           f"all {len(FIGURES)} figures were found on the official gov.uk pages listed in the register "
           f"({len(pages)} of {len(urls)} pages read)")


# ----------------------------------------------------------------------------- main

def main(argv: list[str]) -> int:
    setup_django()
    run_links = "--links" in argv
    skip_tests = "--skip-tests" in argv

    check_1_clean_install("--clean-install" in argv)
    check_2_immigration_coverage()
    check_3_source_coverage()
    check_4_security()
    check_5_original_repo()
    check_6_history()
    section_23 = (ROOT / "README.md").read_text(encoding="utf-8").split("## 23.", 1)[-1].split("\n---", 1)[0]
    if "To be completed by the project owner" in section_23 or "### Use of AI" not in section_23:
        record(7, "Owner-managed README requirement", OWNER,
               "README section 23 and the personal disclosure are the owner's to complete")
    else:
        record(7, "Owner-managed README requirement", PASS,
               "README section 23 holds the owner's disclosure")
    check_8_mandatory_case()
    check_9_links(run_links)
    check_10_technology()
    check_11_tests(skip_tests)
    check_12_error_handling()
    record(13, "Submission deadline", OWNER, "submit before 7 December 2026, 23:59 UK time")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    loom = re.search(r"https://www\.loom\.com/share/[0-9a-f]+", readme)
    if loom:
        record(14, "Personal walkthrough", PASS, f"walkthrough link in README: {loom.group(0)}")
    else:
        record(14, "Personal walkthrough", OWNER, "owner records the 5 to 10 minute Loom and adds the link")
    check_15_factual_accuracy(run_links)

    for number, name, status, evidence in sorted(RESULTS):
        print(f"{number:>2}. [{status}] {name}: {evidence}")

    failed = [n for n, _, s, _ in RESULTS if s == FAIL]
    gates = {n: s for n, _, s, _ in RESULTS if n <= 5}
    print()
    print("Mandatory gates 1-5:", ", ".join(f"{n}={s}" for n, s in sorted(gates.items())))
    print("Passed 1-14:", sum(1 for n, _, s, _ in RESULTS if n <= 14 and s == PASS), "of 14")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
