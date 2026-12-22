# R-F53-8 — F53-MILESTONE-UNSCORED hand #8: two rulings of 2026-12-22 carried into code and architecture

Session A10, worktree wt-A10, 2026-12-22. Hand #8, dispatched from batch B-2026-12-22 (Hussain: "batch approved").
24 of its 25 rows were already DONE in the fold note (A1, ledger addenda 1838 and 1840). Hussain's sitting of
2026-12-22 (ledger addendum 1845) ruled the two asks that were left. This note records what was built on them.
The four steps for both rulings are `research/R-F53-7-stage1-asks.md` (§3.3, §3.7, §7). That note is READY, and
nothing here re-opens it.

## 1. The rulings, verbatim from the record

- **(15) R-CL1159-1** (CL-1159): adopt O5h. S1-1 is read group-sequentially, one look per 63-period window,
  up to K = 12. Each look uses all the excess to date with a Newey-West long-run sd, against the Pocock
  constant 2.3863. `s42_instruments.S11_GROUP_SEQUENTIAL` is switched on in place of O0. His answer: "yes".
- **(9) R-CL1253-1** (CL-1253): O1, the scored count governs. §46.3's wording is repaired through §46.3's
  own route: 180 is the register's size, and the effective count is computed from the scenarios scored.
  Line 179's stale "176 scenarios scored" is corrected. No code change. His answer: "option 1".

## 2. The gap (R3)

**What was missing.** Both answers were in the record and in neither place they govern.
- The S1-1 reader still gave the window rule's verdict. Measured on the shipped code, that rule false-passes
  0.285 over 12 windows (§5).
- §46.3 still read "the gate's effective count is computed from it", meaning the 180-scenario register. The
  code reads the count from the scenarios scored, so the architecture could still be cited for either S1-4
  verdict.

**What the system did in their absence.** S1-1 read O0. A reader of S46 met two counts.

## 3. What was built

**CL-1159.** These changes are in `adaptive_apex/health/s42_instruments.py` and `milestone_score.py`:
- `S11_GROUP_SEQUENTIAL = True`, with a dated note. The old line is struck.
- `_S11` now carries O5h's criterion text. The window rule's text is kept as `_S11_WINDOW` for the OFF branch.
  A reading always carries the criterion of the rule that read it.
- The criterion moved, so `CRITERIA_VERSION` is now 5, pinned with fingerprint `663883dd1f894c33` (CL-745).
  An O5h reading therefore never pools with a window-rule reading in the history.

What the mechanism does that the check does not require:
- Under O5h, the CL-1337 gap refusal reads only the span the looks read. A gap after look 12 cannot refuse,
  or re-date, a verdict that was fixed at look 12. As first built, a gap in the newest window refused every
  reading.
- The reading is dated at the last looked-at date.
- The legs left out are named under O5h, as the window rule names them.

**CL-1253.** In vault `01-architecture/S46-probability-and-stress-assessment.md`:
- Line 79's clause is struck and a dated repair note follows it, citing addendum 1845 (9).
- Line 179's "176" is struck and corrected to 180, with a dated parenthetical.

The other "176" lines (19, 21, 27, 41, 136, 171, 175, 177, 181) describe the original 44-family sizing and its
costs. The ruling did not name them, and they are not touched. They are a LEFTOVER (§6).

## 3a. Sources, legs and agreement

These sources are carried from `research/R-F53-7-stage1-asks.md` §2, where each was read in full. They were
not re-read here: this hand adds no new claim from the literature.

| Grade | Id | Source | Read | Quote | Bears on |
|---|---|---|---|---|---|
| A | T1 | Howard, Ramdas, McAuliffe & Sekhon 2021, *Annals of Statistics*, https://ar5iv.labs.arxiv.org/html/1810.08240 | full (R-F53-7 §2) | "A confidence sequence is a sequence of confidence intervals that is uniformly valid over an unbounded time horizon" | 1159: a reading repeated each window needs error control across looks |
| B | G1 | gsDesign technical manual, keaven.github.io/gsd-tech-manual/testing.html (open-source manual, nothing sold, not peer-reviewed) | full (R-F53-7 §2) | "At 5 equally-spaced analyses, this increases to 0.071, nearly triple the nominal level used for testing at each analysis." | 1159: the window rule's leak, measured here at 0.285 over 12 |
| A- | K1 | Galili et al., "Design effect", WikiJournal of Science (peer-reviewed, not replicated) | full (R-F53-7 §2) | "calculated by dividing the original sample size by the design effect." | 1253: effective n is computed from the sample actually taken, the scored count |

**Simulation leg:** scripts/mc_f53_7_round2.py

**Simulation leg (planted run):** tests/test_f53_hand8_rulings.py

**Agreement:** code, vault and research agree once both rulings are carried. The shipped O5h reproduces the
gate's rule: `nw_sd` and the constant are pinned equal by
`tests/test_f53_hand7_part2.py::test_rcl1159_the_shipped_rule_is_the_simulated_one`. On the null, the shipped
rule reads 5.4-5.7% against the gate's 4.8-5.25%. That is a small disagreement, within the constant's quantile
noise, and it is reported, not acted on (§5). For 1253, the code and K1 already read the scored count, and the
repaired §46.3 now does too. The S46 lines the ruling did not name still carry 176 (§6).

## 4. Classification

Both acts carry a ruling that has been given. Neither adds a new number: 12 looks and 2.3863155126879425 are
the ruled O5h, as shipped behind the switch at d33b513b. No money, venue order, universe or compliance path is
touched.

## 5. Break test F53-MILESTONE-UNSCORED#1

The records are `research/data/R-F53-8/break_f53_8.json` and `research/data/R-F53-8/null_4000.json`, from the
two scripts beside them.

### Break test F53-MILESTONE-UNSCORED#1
- attack the check's own claim :: `py -3.14 research/data/R-F53-8/null_4000.py` — under the null, the SHIPPED O5h reads MET 0.054 and 0.057 (4,000 worlds on each of two fresh seeds), against the nominal 5%. The gate records read 0.048 and 0.0525. The constant is a 95th percentile from 4,000 worlds, so about ±0.35 pp of quantile noise is expected; the realised 5.5% is at the edge of that. Reported, not acted on: moving the constant would be a new number, and that is his.
- include files I did not write :: `tests/test_cl1217_single_witness.py`, `tests/test_cl746_s42_instruments.py` and the 12 other files that read S1-1: 210 collected, 210 passed before the build; 4 went red when the switch was turned on, all asserting NOT_MET on a single window; with 12-window estates (assertions unchanged), 215 collected, 215 passed
- vary the world size :: `research/data/R-F53-8/break_f53_8.json` null_met_rate at 1, 4, 12 and 13 windows (0.024, 0.024, 0.064, 0.063 at N = 1,000). The 13-window rate equals the 12-window rate: the verdict is fixed at look 12
- try the obvious fix and show it is wrong :: `research/data/R-F53-8/break_f53_8.json` flip_only_fingerprint 2f9d0c0cdbd5cfb9 = version 4's. Flipping only the switch leaves the criterion text and version unmoved, so O5h readings would pool with window-rule readings. Flipped alone on 28488de9, the window-13 gap also refuses the look-12 verdict: `tests/test_f53_hand8_rulings.py::test_rcl1159_plant_a_window_after_look_12_cannot_refuse_the_verdict`
- run it where I did not write the tests :: `research/data/R-F53-8/break_f53_8.json` live_s1_1_switch_True and live_s1_1_switch_False: the live store reads UNMEASURED, AWAITING_HORIZON, 36 of 63 book dates, under both rules. No live verdict moves today
- reproduce on the unchanged code first :: `tests/test_f53_hand8_rulings.py` on 28488de9's two source files: 4 failed (the plants), 1 passed (the CL-1337 twin)
- walk it on the AST, not on a string :: `research/data/R-F53-8/break_f53_8.json` switch_readers_ast: the switch is read only at `adaptive_apex/health/milestone_score.py:542` and `:547`; the 3 string hits are test monkeypatches

## 6. Leftovers

- S46's other "176" lines (19, 21, 27, 41, 136, 171, 175, 177, 181) still state the original 44-family sizing,
  its costs and the deterministic "score the full 176". The ruling named only line 79's clause and line 179,
  so these are not touched. Whether they are history or stale is the same §46.3 wording question, and it is
  named to amos-assistant.
- The realised null rate of 5.4-5.7% (§5, item 1) is reported to amos-assistant for information. No action.
