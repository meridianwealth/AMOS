# R-CL1451-1 — R-CL1007-1's gates: C3 reads the ledger its own build changed

F35-SITTING-RULING-ROUTE / CL-1451, session A2, worktree wt-A2, 2026-12-11. Logged by A2 through the door
(vault 24d492f5). The row needs a ruling: a re-point of a check is Hussain's (R3). Under his standing instruction
(ledger 0766b79b; amos-assistant's relay of 2026-12-11, "an open ruling never stops a build"), it is researched by
the four steps and the recommendation is built PROVISIONAL.

**Four-step: step 1 of 4**

## 1. The question

`scripts/mc_r_cl1007_1_cue_and_dispositions.py` (run 1) and `scripts/mc_r_cl1007_1_run2.py` (run 2) are R-CL1007-1's
step-4 gates. Their C3 asks that the bare cue re-queue ADD-766, ADD-945 and ADD-1515 on the LIVE ledger. Addendum
1646, the build those gates confirmed, wrote dispositions for all three. Since CL-1150's harness repair (2ac73998)
both gates run, and both read C3 False (`research/f35_runs/mc_r_cl1007_1_run2_repaired.txt`). The question is how
C3 is read from now on. CL-1089 is the same shape: CL-1047's gates went stale on CL-1047's own build, and Hussain
RULED R-CL1089-1 "yes" to re-pointing them.

## 2. Step 1 — each option broken alone on the stores

**A. Pin each gate's one ledger read to the bytes at its own pre-registration commit** (c6cbfdb1 for run 1,
e29a4e73 for run 2), through `git show`. Measured on this tree, derived from data
(`research/measure_cl1451_pinned_ledger.py`, output `research/f35_runs/measure_cl1451_pinned_ledger.txt`): each
gate, run unchanged except for that read, reproduces its recorded criteria line EXACTLY. Run 1 reads `C1 True  C2
True  C3 True  C4 False (SILENT)  C5 True`, its recorded RED on C4 alone. Run 2 reads every clause True, its
recorded GREEN. A breaks on nothing measured. Its cost: the gate no longer reads today's ledger, so it cannot
see a later ledger that re-opens the R2 break. That job belongs to the shipped reader's own tests
(`tests/test_cl1007_negated_provisional_cue.py`), not to a step-4 record.

**B. Retire both gates from selection.** No mechanism removes a `scripts/mc_*` gate from the release's glob short
of moving it. Both paths are cited in the ledger (1636, 1646) and in their research note, and `verify_citations`
refuses an addendum that cites a missing file (CL-1013). B breaks the record it would tidy.

**C. Carry them as accepted reds under R-CL958-1.** An entry's clauses are exactly what its RECORDED run read RED.
Run 2's record read nothing RED, so no entry can carry its C3. Run 1's record read C4 alone, so C3 stays outside
the set. C breaks on the class's own rule.

**D. Leave them.** Both read RED on every promotion and close that selects the rulings reader, with this row as
the only owner. D is the defect.
