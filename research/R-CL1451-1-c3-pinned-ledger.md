# R-CL1451-1 — R-CL1007-1's gates: C3 reads the ledger its own build changed

F35-SITTING-RULING-ROUTE / CL-1451, session A2, worktree wt-A2, 2026-12-11. Logged by A2 through the door
(vault 24d492f5). The row needs a ruling: a re-point of a check is Hussain's (R3). Under his standing instruction
(ledger 0766b79b; amos-assistant's relay of 2026-12-11, "an open ruling never stops a build"), it is researched by
the four steps and the recommendation is built PROVISIONAL.

**Four-step: step 2 of 4**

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

## 3. Step 2 — graded sources, full text, at each break

The quotes are those R-CL995-1 read at full text, through a research leg (`research/R-CL995-1-misshaped-at-pin.md`,
section 3). They are reused here, not re-read.

| Grade | Source | URL | Bears on |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz and Yoo, *The Oracle Problem in Software Testing: A Survey*, IEEE TSE 41(5), 2015 | https://doi.org/10.1109/TSE.2014.2372785 | A: the previous version as the oracle; B and D: a partial oracle stated |
| A | Jia and Harman, *An Analysis and Survey of the Development of Mutation Testing*, IEEE TSE 37(5), 2011 | https://doi.org/10.1109/TSE.2010.62 | A's repair: a re-pointed check must still kill the mutant it was written for |

**At A.** Barr et al. 2015, s5.3, p.15, **arguing the other way**: *"It rests on the implicit assumption that the
previous version can serve as an oracle for existing functionality."* Pinning C3 to the ledger at the
pre-registration makes the previous record the oracle, and that assumption is exactly what A leans on. It holds
here because the question C3 answers is fixed in time: did the bare cue, on the ledger as it stood, re-queue the
three answered raises? A later ledger is a different question, and the shipped reader's own tests own it. Barr's
caution is why A must not be applied to a clause asking about the present.

**At B and D.** Barr et al. 2015, s2.3, p.5: *"While test oracles cannot, in general, be both sound and complete, we
can, nevertheless, define and use partially correct test oracles."* A step-4 record is a partial oracle for its
moment. Retiring it (B) or leaving it failing (D) treats that partial oracle as a broken complete one.

**A's repair, by Jia and Harman 2011.** A change to a check is honest only if the mutant it was written to kill is
still killed. Here the mutant is the bare cue. Under A, C3 still reads it re-queueing all three raises on the
pinned ledger (`research/f35_runs/measure_cl1451_pinned_ledger.txt`, C3 True), so the mutant is still killed.
