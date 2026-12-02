"""Iterative tax-equalisation gross-up.

Solves T = UKTax(I + T), where I is net home pay after hypothetical deductions
plus UK taxable benefits. Reports initial tax, tax-on-tax and total employer-
paid tax, checks the residual, and raises a clear error if it does not
converge (register entries TE-01 and TE-04, decision D-03).
"""
