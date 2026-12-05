"""Official sources for the immigration assessment (register IM-01 to IM-14, VI-01 to VI-06)."""

from .sources import Source

_ENTRIES = [
    Source("IM-01", "GOV.UK: Senior or Specialist Worker visa (Global Business Mobility)", "https://www.gov.uk/senior-specialist-worker-visa"),
    Source("IM-02", "GOV.UK: Senior or Specialist Worker visa, how much it costs", "https://www.gov.uk/senior-specialist-worker-visa"),
    Source("IM-03", "GOV.UK: Pay for UK healthcare as part of your immigration application", "https://www.gov.uk/healthcare-immigration-application/how-much-pay"),
    Source("IM-04", "GOV.UK: Senior or Specialist Worker visa, savings and maintenance", "https://www.gov.uk/senior-specialist-worker-visa"),
    Source("IM-05", "GOV.UK: UK visa sponsorship for employers (licence and certificate fees)", "https://www.gov.uk/uk-visa-sponsorship-employers"),
    Source("IM-06", "Home Office: sponsor guidance part 2, Immigration Skills Charge (section S5)", "https://www.gov.uk/government/publications/workers-and-temporary-workers-guidance-for-sponsors-part-2-sponsor-a-worker"),
    Source("IM-07", "HMRC: income tax treatment of Immigration Skills Charge and Certificate of Sponsorship fees", "https://www.gov.uk/government/publications/income-tax-treatment-of-immigration-skills-charge-and-certificate-of-sponsorship-fees"),
    Source("IM-08", "GOV.UK: Get a faster decision on your visa", "https://www.gov.uk/faster-decision-visa-settlement"),
    Source("IM-09", "GOV.UK: Visa processing times for applications outside the UK", "https://www.gov.uk/guidance/visa-processing-times-applications-outside-the-uk"),
    Source("IM-11", "GOV.UK: Healthcare surcharge for part of a year", "https://www.gov.uk/healthcare-immigration-application/how-much-pay"),
    Source("IM-12", "Home Office: when the Immigration Skills Charge is payable", "https://www.gov.uk/government/publications/workers-and-temporary-workers-guidance-for-sponsors-part-2-sponsor-a-worker"),
    Source("IM-13", "GOV.UK: permission length and faster decisions", "https://www.gov.uk/senior-specialist-worker-visa"),
    Source("IM-14", "Immigration (Health Charge) Order 2015, article 4: amount of the charge", "https://www.legislation.gov.uk/uksi/2015/792/article/4"),
    Source("VI-01", "GOV.UK: Electronic Travel Authorisation (ETA)", "https://www.gov.uk/eta"),
    Source("VI-02", "GOV.UK: Standard Visitor visa", "https://www.gov.uk/standard-visitor"),
    Source("VI-03", "GOV.UK: Visiting the UK as an EU, EEA or Swiss citizen", "https://www.gov.uk/guidance/visiting-the-uk-as-an-eu-eea-or-swiss-citizen"),
    Source("VI-04", "GOV.UK: Check if you need a UK visa", "https://www.gov.uk/check-uk-visa"),
    Source("VI-05", "HMRC: help with short-term business visitors (GFC19)", "https://www.gov.uk/government/publications/help-with-short-term-business-visitors-gfc19"),
    Source("VI-06", "GOV.UK: Prove your right to work to an employer", "https://www.gov.uk/prove-right-to-work"),
]

IMMIGRATION_SOURCES = {entry.id: entry for entry in _ENTRIES}


def get_immigration_sources(*ids: str) -> list[Source]:
    seen: list[str] = []
    for source_id in ids:
        if source_id not in IMMIGRATION_SOURCES:
            raise KeyError(f"Unknown source identifier: {source_id}")
        if source_id not in seen:
            seen.append(source_id)
    return [IMMIGRATION_SOURCES[i] for i in seen]
