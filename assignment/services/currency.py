"""Currency conversion between Swiss francs and pounds sterling.

All amounts are `Decimal`. The exchange rate is quoted as CHF per GBP 1, so a
CHF amount is converted to GBP by dividing by the rate (decision D-02 in
docs/research_sources.md).
"""
