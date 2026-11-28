# 2026-10-08 — PARTIAL re-run (CL-232, ruled 2026-10-14)

**This is NOT the 2026-10-08 weekly measurement.** The record is the sibling
folder `artifacts/counterfactual/2026-10-08/`, as committed in 346b10c: a
complete run over all eight sampled cost points (20 to 140 bps).

This folder holds a second run of the same day and seed (20260916), started
by a restart (CL-245's shape). It re-judged only 20, 33, 50, 66 and 80 bps
before it stopped. Its top-level `summary.json` lists 100, 120 and 140 as not
measured. The second run wrote over the first in place, so the 2026-10-08
folder showed 80 deleted and 11 rewritten committed files. Under the ruling,
those files were restored byte-for-byte from 346b10c, and the second run's own
files were copied here with SHA-256 checked before removal:

* the 11 files it rewrote: the top `summary.json` and `rows.jsonl` +
  `summary.json` for rt20, rt33, rt50, rt66 and rt80;
* its 80 working files: `isolation_<pid>.json` and `scratch_pool_<pid>.jsonl`
  for those five points.

The two runs agree. Every sampled point has 0 final passes in both. The
toll-leg counts differ by 0 to 5 cells, because the pool had grown by 11
judged cells (5,451 against 5,462) by the second run. No reader opens this
folder: `adaptive_apex/research/cost_sensitivity.py` `read_judged_artifacts`
reads `artifacts/counterfactual/<run_on>/` by exact date.

Hussain, verbatim: *"recommendation taken"*. The record is the dated note under
`MILESTONE_LEDGER.md` addendum 665.
