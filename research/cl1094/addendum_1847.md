
## Addendum 1847 — F118 / CL-1094 PARTLY BUILT at 7c03809a: five of the 27 never-GREEN release gates enter R-CL958-1's class on exactly their recorded runs' RED clauses; the other 22 routed (2026-12-22, session A4, worktree wt-A4)

**Context.** CL-1094 (F118) names 27 gates that never read GREEN and fail every promotion that selects them, with no row
carrying them. Route, differential and per-gate dossiers: `research/R-CL1094-never-green-gates.md` and
`research/cl1094/`. Claim PROVISIONAL on `research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md` (READY).

**THE GAP (R3).** R-CL958-1 (RATIFIED, addendum 1542 item 16) admits a step-4 result gate on a settled row, on exactly
the clauses its recorded run reads RED. Five of the 27 qualify today, but none had an entry. Each therefore failed every
promotion on a RED that is its own ruled, recorded result. Three of them were excluded on 2026-11-30 only because their
rows were open (CL-910, CL-955), and those rows have since settled.

**BUILT (7c03809a).** `adaptive_apex/governance/accepted_reds.py`:
- Four fail-closed readers: `_cl1006_print`, `_cl910_seed_json`, `_cl955_print`, `_cl973_1_json`.
- Five `CLASS_ENTRIES`:
  - mc_cl1006_calibration_bytes {I2, I6}: CL-1006 FIXED 1484, R-CL1006-1 RATIFIED 1542 item 15.
  - mc_cl910_fresh_step4 {J3}: CL-910 FIXED 1441.
  - mc_cl910_registration_options {I1, I7}: CL-910 FIXED 1441.
  - mc_cl955_turnover_basis {C1, C2}: CL-955 FIXED 1617.
  - mc_cl973_1_extent {J2}: CL-973 FIXED 1447, R-CL973-1 RULED 1585.
- No gate, threshold or criterion is changed. No new number. Not a retirement: any other clause, a TIMEOUT or a GREEN still
  fails.

**What the mechanism does that the check does not require.** The tests re-read each entry's clauses from its committed
record, so an entry cannot drift from the run it cites. Each reader refuses a print it does not fully understand:
- a count that disagrees with its lines;
- a planted run or a missing seed;
- a VOID run;
- an early refusal with no record;
- a plant that did not fail.

**PROOF.**
- `tests/test_cl1094_class_entries.py`: 23 collected, all 23 FAILED on 172322399, 23 passed after.
- The class's pinned tables were extended by function identity (12 and 43 test functions before and after).
- accepted_reds neighbours: 8 files, 216 collected, 216 passed.
- Focused set: 203 collected, 203 passed.
- fix_blast `--commit 7c03809a`: 0 moved beyond noise, 0 appeared, 0 vanished (`artifacts/fix_blast/cl1094_2026-12-21.json`).

**ROUTED, not built (note section 9).**
- Rows provisional or absent: cl946 x2, cl964_1, s13_neff. Each keeps failing with its owner.
- Superseded or answered research gates whose records read GREEN, PASS or UNSOUND: cl780, rcl978_1, rf193, r_cl1021_1,
  cl993, cl994. These wait on CL-1218's governed retirement route, which this cluster also owns.
- cl964_1's `raise SystemExit` argument refusal, read RED: a harness gap of CL-956's shape.
- cl894: a new red on a PASS record, J unknown.
- The 10 TIMEOUT gates and CL-1148's cl245 are being timed ALONE for addendum 984's budgets
  (`research/cl1094/solo_2026-12-21.out.jsonl`). So far mc_cl1035_parked_release is GREEN in 2,674.7 s and
  mc_cl22_fold_screen GREEN in 1,191.1 s.

**Recorded, not built.** The register's CL-1006 Status still reads PROVISIONAL, although R-CL1006-1 was RATIFIED in
addendum 1542 item 15. That is a stale cell; the entry cites the FIXED build, 1484.

LEFTOVERS:
- LIMIT CL-1094 five of 27 entered under R-CL958-1, the other 22 routed in research/R-CL1094-never-green-gates.md section 9, row stays OPEN

FILES. `adaptive_apex/governance/accepted_reds.py`, `tests/test_cl1094_class_entries.py`,
`tests/test_cl958_class_accepted_reds.py`, `tests/test_cl474_accepted_reds.py`,
`tests/fixtures/cl958_gate_outputs/` (five outputs), `research/R-CL1094-never-green-gates.md`, `research/cl1094/`,
`artifacts/fix_blast/cl1094_2026-12-21.json`, `MILESTONE_LEDGER.md` (this addendum).

RULINGS: none yet. None is needed for these five entries: R-CL958-1 is ratified for this class. Retiring any of the
superseded gates is CL-1218's route, and each retirement that stands on a ruled pre-registration is Hussain's, per gate.
