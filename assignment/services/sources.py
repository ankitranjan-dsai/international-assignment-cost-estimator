"""Official sources for the tax, social security and relocation rules.

Each entry points at the matching row of docs/research_sources.md. The
estimator attaches these identifiers to every rule it shows so that the page
can print the link next to the number. Immigration sources live in
`immigration_sources.py`.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    url: str


_ENTRIES = [
    Source("UK-01", "GOV.UK: Income Tax rates and Personal Allowances", "https://www.gov.uk/income-tax-rates"),
    Source("UK-02", "GOV.UK: Income Tax rates and bands (2026 to 2027)", "https://www.gov.uk/income-tax-rates"),
    Source("UK-03", "GOV.UK: Rates and thresholds for employers 2026 to 2027", "https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027"),
    Source("TE-01", "HMRC PAYE Manual PAYE81740: tax-equalised employees", "https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye81740"),
    Source("TE-02", "HMRC HS212: tax equalisation self assessment helpsheet", "https://www.gov.uk/government/publications/tax-equalisation-hs212-self-assessment-helpsheet"),
    Source("TE-04", "HMRC PAYE Manual PAYE72028: how to gross up", "https://www.gov.uk/hmrc-internal-manuals/paye-manual/paye72028"),
    Source("TE-06", "HMRC: Guidance for globally mobile employees", "https://www.gov.uk/government/publications/globally-mobile-employees"),
    Source("RL-01", "GOV.UK: Expenses and benefits, relocation", "https://www.gov.uk/expenses-and-benefits-relocation"),
    Source("RL-02", "HMRC Employment Income Manual EIM03104: change of main residence", "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03104"),
    Source("RL-03", "HMRC Employment Income Manual EIM03117: temporary living accommodation", "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03117"),
    Source("RL-04", "HMRC Employment Income Manual EIM03139: flat-rate allowances", "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim03139"),
    Source("RL-05", "HMRC Employment Income Manual EIM00580: payments of the employee's own bills", "https://www.gov.uk/hmrc-internal-manuals/employment-income-manual/eim00580"),
    Source("RL-06", "HMRC National Insurance Manual NIM06120: removal expenses", "https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim06120"),
    Source("RL-07", "HMRC National Insurance Manual NIM16251: Class 1A on removal benefits", "https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim16251"),
    Source("SS-01", "GOV.UK: Social security contributions for workers coming to the UK from the EEA or Switzerland", "https://www.gov.uk/guidance/social-security-contributions-for-workers-coming-to-the-uk-from-the-eea-or-switzerland"),
    Source("SS-03", "UK-Switzerland Convention on Social Security Coordination, Article 14 (detached workers), Article 18 and Annex 1 Articles 13, 14 and 17", "https://backend.bsv.admin.ch/fileservice/sdweb-docs-prod-bsvmigch-files/files/2025/07/16/cd3cfc7d-cf63-4a29-9326-c4c11465b413.pdf"),
    Source("SS-04", "Joint Administrative Committee advisory decision 02/2025 on Article 14 of the Convention", "https://assets.publishing.service.gov.uk/media/6978805bf909df76c5e71f89/JAC-advisory-decision-02-2025.pdf"),
    Source("SS-05", "Swiss Federal Social Insurance Office: relations with the United Kingdom (status of the Convention)", "https://www.bsv.admin.ch/en/brexit-en"),
    Source("CH-01", "ESTV circular 2-215-D-2025: federal direct tax tariff 2026", "https://www.estv.admin.ch/dam/de/sd-web/vFK3ntWLQ4s4/2-215-D-2025-d.pdf"),
    Source("CH-02", "ESTV: federal tax lookup table 58c, 2026", "https://www.estv.admin.ch/dam/de/sd-web/gnde9CmEsalK/dbst-tairfe-58c-2026-dfi.pdf"),
    Source("CH-04", "ESTV: federal guidance form 2a, tax period 2026 (professional costs and insurance premiums)", "https://www.estv.admin.ch/dam/de/sd-web/oQ0wWcDmCJTS/2a-2026-de.pdf"),
    Source("CH-05", "Canton of Zurich: income tax tariff 2026 (ESTV booklet)", "https://www.estv2.admin.ch/stp/kb/zh-de.pdf"),
    Source("CH-06", "Canton of Zurich: deductions 2026 (ESTV booklet)", "https://www.estv2.admin.ch/stp/kb/zh-de.pdf"),
    Source("CH-07", "Canton of Zurich: municipal tax multipliers (cantonal 95%)", "https://www.zh.ch/de/steuern-finanzen/steuern/steuerstatistiken/aktuelle-gemeinde-steuerfuesse.html"),
    Source("CH-08", "City of Zurich: tax calculation (municipal multiplier 119%)", "https://www.stadt-zuerich.ch/de/lebenslagen/steuern/natuerliche-personen/steuerberechnung.html"),
    Source("SW-01", "AHV/IV: Leaflet 2.01 contributions to AHV, IV and EO", "https://www.ahv-iv.ch/p/2.01.d"),
    Source("SW-02", "AHV/IV: Leaflet 2.08 unemployment insurance contributions", "https://www.ahv-iv.ch/p/2.08.d"),
    Source("SW-04", "Federal Social Insurance Office: key figures 2026", "https://www.bsv.admin.ch/dam/de/sd-web/BRUYfz2Acy-R/Sozialversicherungen%20der%20Schweiz%20(Taschenstatistik)%202026.pdf"),
]

SOURCES = {entry.id: entry for entry in _ENTRIES}


def get_sources(*ids: str) -> list[Source]:
    """Return the sources for the given identifiers, keeping order, no repeats."""
    seen: list[str] = []
    for source_id in ids:
        if source_id not in SOURCES:
            raise KeyError(f"Unknown source identifier: {source_id}")
        if source_id not in seen:
            seen.append(source_id)
    return [SOURCES[i] for i in seen]
