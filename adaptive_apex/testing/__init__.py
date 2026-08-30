"""The testing loop — the deployment-side road-tester (spec v3, ratified
with corrections 2026-08-30, ledger addendum 138).

Runs BESIDE the creation loop; the scorecard is the only interface.
Single-writer: this package writes scorecard GREY fields only — never a
recipe, a creation score, or a judge record.
"""
