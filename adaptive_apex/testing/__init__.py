"""The testing loop — the deployment-side road-tester.

Spec: `amos_testing_loop_v3.yaml` (ratified with corrections 2026-08-30,
ledger addendum 138), as amended by `amos_testing_loop_v4_overlay.yaml`
(2026-09-03). File names added 2026-09-10 (addendum 244): the docstring
said "spec v3" and never named the file — the C9 hygiene class.

Runs BESIDE the creation loop; the scorecard is the only interface.
Single-writer: this package writes scorecard GREY fields only — never a
recipe, a creation score, or a judge record.
"""
