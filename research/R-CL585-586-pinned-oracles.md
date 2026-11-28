# R-CL585-586: two gates scored on a pinned record, the live record listed (the CL-460 pin), built

*Session A7, worktree wt-A7, cluster F118-RELEASE-GATE-CLEARING, 2026-11-16. Both rows read "eng | no — the
repair is the CL-460 pin" in the register. The station-3 note (`research/R-F118-station3-2026-11-16.md` section 1,
5c8dcf5b) located them. This note is the build.*

## Route

**CL-585.** The claim: `mc_cl394` reads RED (6 of 7 invariants). File and quote: `scripts/mc_cl394_ruled_negation.py`
`mono = arm_monotone(OLD, NEW, led)` / `sit = arm_sitting(OLD, NEW, led)`, where `led` is the live
`MILESTONE_LEDGER.md`. R4 step 2, the gate's own docstring, answered: N5 was already corrected on 2026-10-26 to read
the ledger at a pinned commit (*"the first form read the live ledger and went RED at HEAD the moment addendum 919
quoted ..."*). N7 still read the live ledger. Measured on HEAD 1379b675, only N7 fails:
`rows_only_new` = CL-02, CL-03, CL-26 and **CL-542**, and `anchors_only_old` gains **ADD-1184.note7**. Both arrived
after N7 was re-pointed (cd3ad9c1, 2026-10-28).

**CL-586.** The claim: `mc_f93` crashes with `CostScheduleAbsent` for 009150.KO as of 2026-10-26. The register row
places it in `_book` (the live T2 book). R4 step 5, the store that records what happened (the traceback in this
tree), says otherwise: the crash is in **`i2`**, through `_r`, because `_ibkr(reg)` lists every IBKR instrument the
code registry holds, and 009150.KO's schedule is effective 2026-11-04. **Clause (a), a contradiction between two
owners, is the finding:** both live inputs are real. The registry crashes I2, and the live book makes the decision
price strategies its oracle never judged (33 members new since the record, and 11 with changed budgets). A third
live input surfaced when the worktree run crashed: `_gbpusd` read `cell_cost.CACHE_DIR`, which is relative to the
working directory, so the run found no closes and crashed on `random.choice([])`.

## Differential

(a) The reader or the cost code regressed: refuted for both. With the record pinned, mc_cl394 reads 7 of 7. On
mc_f93, I1 to I7 and I9 to I11 hold, and the decision adopts D_AUTO as the record builds.
(b) The oracle reads a growing live record against a fixed expectation: supported for both. The drift is exactly
the rows, anchors, members and instruments that arrived after each pin.

## Gap

Neither gate could tell "the record grew" from "the code regressed". mc_cl394 read growth as a regression (RED with
the reader as ruled). mc_f93 read growth as a crash (no verdict at all). In their absence, both were carried by name
in `config/promotion_carried.json` (CL-585, CL-586), and a real regression would have read as the same standing state.

## Classification

Eng, no ruling. The register's ruling cell says the repair is the CL-460 pin, already ruled in shape (R-F118-1,
addendum 939; R-F118-2, addendum 936). No threshold, invariant or expectation moves: each oracle is scored on the
record it judged. The pins themselves are a re-point by R-F118-2's route, stated in each docstring.

## Pre-mortem

Assume these failed in a month. Why?
1. The pinned text goes stale and hides a real regression on newer text. Guarded: the live drift is printed in
   every record (`since_pin`, `live_book_since_pin`, `ibkr_after_pin`). A reader of the record sees the new members.
   Moving a pin is a re-point, done by its own act.
2. `git show` of the pin fails in a shallow or exported tree. Then `_ledger_at` raises and the gate exits with no
   verdict, which is loud, never GREEN.
3. The frozen book's `trades_yr` is wrong. It feeds only the descriptive drag figure, never the verdict, and its
   provenance is stated in the file.
4. A registry schedule is back-dated before KNOWN with `recorded_at` after it. `_known_at_pin` reads both times,
   as `resolve` does, so a back-dated restatement is listed, not priced.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov (2014), "An Empirical Analysis of Flaky Tests", FSE | Dependence on external resources and environment is a leading root cause of flaky tests, and isolating the input is the common fix | Both gates read an external, growing record |
| A | Barr, Harman, McMinn, Shahbaz & Yoo (2015), "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5) | An oracle's expectation is a judgement of particular inputs, and it stays valid only for those inputs | N7's RATIFIED_ADDS and the decision's book were judged on one text each |
| B | Fowler (2011), "Eradicating Non-Determinism in Tests" (practitioner essay; ThoughtWorks sells consulting) | Pin what a test reads from the outside world, or the test's verdict tracks the world | Shapes the form: pin, and list what moved |
| A (the other way) | Luo et al. (2014), same paper, on fixes | Some flaky-test "fixes" remove the dependency and with it the check, which masks real bugs | Real risk. Answered by listing the live drift in every record instead of dropping it |

## Reconciliation

The code (live reads), the vault (both rows: "the CL-460 pin") and the research (isolate the input, keep the check)
agree on the form. The disagreement is with the register's locus for CL-586: it named `_book`, but the crash was in
`i2`. Both were live inputs, so both are pinned, and the register's cell is corrected by the FIXED cell's evidence.

## Measured

Measured on this tree (HEAD 1379b675 before, worktree after):
- mc_cl394 before: RED (6 of 7), N7 failing. After: **GREEN (7 of 7)**. `since_pin` lists `rows_only_new` CL-542
  and `anchors_only_old` ADD-1184.note7. `--plant-old --seed 20261116`: RED (3 of 7).
- mc_f93 before: crash, `CostScheduleAbsent` in i2. After: a verdict. I2 holds, and `ibkr_after_pin` lists 5
  (009150.KO, ABBN.SW, DPLM.LSE, MCK.US, PSO.US). The live book lists 33 new members and 11 changed against the pin.
  The decision adopts D_AUTO, the record's route, with D_AUTO's figures identical to the r928 record. D_EXPL and
  D_MAX move in the third decimal because the live GBPUSD cache was revised (the same 252 closes, different values).
  That is listed here and does not touch the verdict.
- Derived from data: the frozen book is the r928 record's `decision.strategies`. `trades_yr` comes from the live
  `data/tester/strategy_metrics.json`, read 2026-11-16.

## Simulation

`scripts/mc_cl394_ruled_negation.py` (fixed seeds 20261026 and 394, 300 worlds per class) GREEN, and its plant RED.
`scripts/mc_f93_fx_conversion.py` (seed 20261026, 4000 worlds a strategy) now reaches a verdict. It reads **RED on
I8 only**, a separate defect the crash had hidden: CL-399's fix (e57bf3be, 2026-11-13) split the ISUS gaps into six
sentences, and I8's re-join handles only the old one-character shape. That was logged through the door as
**CL-735** (F118, owned by A7). mc_f93's carried entry stays under CL-586 until CL-735's vault row is committed
(a promotion refuses a carried fault that is not open on the record), and then it is re-pointed to CL-735.

**Agreement:** the code, the register and the research agree on the pin-and-list form for both gates. They
disagree on CL-586's locus (`_book` in the register, `i2` in the traceback), and both are built. On mc_f93 the
measurement disagrees with "fixed means GREEN": the gate now reaches a verdict, and that verdict names a new fault.
