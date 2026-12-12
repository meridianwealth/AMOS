# R-CL1451-1 — R-CL1007-1's gates: C3 reads the ledger its own build changed

F35-SITTING-RULING-ROUTE / CL-1451, session A2, worktree wt-A2, 2026-12-11. Logged by A2 through the door
(vault 24d492f5). The row needs a ruling: a re-point of a check is Hussain's (R3). Under his standing instruction
(ledger 0766b79b; amos-assistant's relay of 2026-12-11, "an open ruling never stops a build"), it is researched by
the four steps and the recommendation is built PROVISIONAL.

**Four-step: step 4 of 4**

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

Verbatim, one per line (as read at full text by R-CL995-1's research leg):
- Barr et al. 2015, s5.3, p.15: *"It rests on the implicit assumption that the previous version can serve as an oracle for existing functionality."*
- Barr et al. 2015, s2.3, p.5: *"While test oracles cannot, in general, be both sound and complete, we can, nevertheless, define and use partially correct test oracles."*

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

## 4. Step 3 — refine, and the recommendation

**A' (refined A), recommended.** Each R-CL1007-1 gate reads its ledger from the bytes at its own pre-registration
commit, through one helper: `git show <commit>:MILESTONE_LEDGER.md`, with c6cbfdb1 for run 1 and e29a4e73 for run 2.
That replaces `(REPO / "MILESTONE_LEDGER.md").read_text(...)`. Nothing else changes: no arm, plant, criterion
or print. The gate states the pinned commit in its output, so a reader of its verdict sees which record it judged.
Two refinements over A:
1. **Fail closed when the commit is missing.** If git cannot serve the pinned bytes (a shallow clone, a release
   copy without history), the gate exits with `gate_report`'s harness-error code 70, read as ERROR and never
   RED or GREEN (`release_gates.HARNESS_ERROR_RC`, CL-449).
2. **Run 1 becomes a class entry under R-CL958-1.** CL-1007 is FIXED (1646), and run 1's recorded RED is C4 alone,
   which the pinned gate reproduces. That entry is CL-1152's pattern; it is built with this row only if A' lands.

**What A' does that the check does not require.** The row asks only that C3 stop failing. A' makes each step-4 gate
judge the record it was registered against, says so in its output, and refuses rather than guesses when that
record cannot be read.

**Break-test, to pre-register:**
- pinned, run 1 reproduces its recorded criteria line exactly, and run 2 does too;
- unpinned (today's live read), C3 reads False on both, so the plant of the defect is RED;
- a missing commit makes the gate exit 70, not 0 or 1;
- the bare cue's mutant is still killed: C3 True on the pinned ledger.

**Pre-adoption checklist.**
- Reused holdout: none.
- Hindsight labels: none; the pinned bytes predate the build.
- Small N: three raises, as registered.
- Uncounted trials: the four options are named here.
- Cost: none.
- A settled ruling it re-opens: none. R-CL1007-1's own question is untouched, and R-CL1089-1 RULED the same shape
  "yes".
- An existing module it duplicates: none; `git show` is the route R-CL1089-1's re-point used.

**Recommendation: A', built PROVISIONAL.** Overturn = revert the two gates' ledger-read lines.

## 5. Step 4 — pre-registration

**Simulation leg:** scripts/mc_r_cl1451_1_pinned.py

Written and committed BEFORE its gate, `scripts/mc_r_cl1451_1_pinned.py`, which is committed alone after this
section. It applies A' to each R-CL1007-1 gate, unchanged except for its one ledger read, and prints to stdout.
Fixed seed 1451, declared and unused: nothing is sampled.

**Conditions, fixed now.**
- **K1:** pinned to c6cbfdb1, run 1's criteria line equals the line recorded in `research/f35_runs/mc_r_cl1007_1_run.txt`.
- **K2:** pinned to e29a4e73, run 2's criteria line equals the line recorded in `research/f35_runs/mc_r_cl1007_1_run2.txt`,
  and its rc is 0.
- **K3, the plant of the defect:** unpinned (today's ledger), both gates read C3 False.
- **K4:** pinned to a commit git cannot serve, the read raises the harness error. It is never a criteria line.
- **K5, the mutant killed:** C3 True on both pinned runs.

GREEN iff K1 to K5 all hold. One run, no re-runs, no amendments. On any miss, A' is not built.

## 6. Step 4 — results

The gate is `scripts/mc_r_cl1451_1_pinned.py` (58232f5f), committed alone after the pre-registration (dfa8a994). It
was compiled, never run, before commit. Run once, with the output kept verbatim in
`research/f35_runs/mc_r_cl1451_1_run.txt`: **GREEN**, K1 to K5 all True.
- **K1, K2:** pinned to c6cbfdb1 and e29a4e73, each gate's criteria line equals its record. Run 2's rc is 0.
- **K3:** on today's ledger both read C3 False, so the plant of the defect stays RED.
- **K4:** an unservable commit raises the harness error.
- **K5:** C3 True on both pinned runs, so the bare-cue mutant is killed.

Nothing was re-run or amended. **A' is adopted as the build, PROVISIONAL**, pending Hussain's ruling on
R-CL1451-1. Overturn = revert the two gates' ledger-read lines.

**Agreement:** step 1's measurement and the gate agree line for line. The pinned gates reproduce their records,
and the unpinned ones read only C3 differently, which is the record moving, not the reader. Barr et al.'s caution
(step 2) bounds A' to step-4 records of a fixed moment; it would not fit a clause about the present, and none is
pinned.

*Dated note, 2026-12-11 (session A2, the build):* A' is built in both gates (`PINNED_AT`, `pinned_ledger`, exit 70 when
unservable). Pinned, run 1 reads RED on C4 alone and run 2 reads GREEN
(`research/f35_runs/mc_r_cl1007_1_cue_and_dispositions_pinned.txt`, `research/f35_runs/mc_r_cl1007_1_run2_pinned.txt`), and run 1 is a class entry
under R-CL958-1 on {C4}. This gate's own "unpinned" arm had patched the ledger file read, which the build removed, so
it would have gone stale on its own build exactly as C3 did. `run_gate` now serves each arm through the built
gate's `pinned_ledger`, in the same act. Re-run after the build (`research/f35_runs/mc_r_cl1451_1_postbuild.txt`):
K1 to K5 True, GREEN.
