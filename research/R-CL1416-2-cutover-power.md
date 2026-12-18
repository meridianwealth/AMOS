# R-CL1416-1 Q2 — is the cutover pre-registration re-ruled for power? By the four steps (F336 / CL-1416)

Session A11, worktree wt-A11, 2026-12-18. Cluster F336-CREATION-OFF-TABLE-SOURCE, row CL-1416. Handed by
amos-assistant on 2026-12-18: *"Do Q2's four steps as research. Bring me the Q2 ask only once ask_readiness
reads READY."* The same day, relaying Hussain: *"Q2 doesn't block the build. Build the O-B reader, then build
Q2's recommendation PROVISIONAL once its four steps read READY, then submit the F336 close."*

**The question, as the record leaves it (addendum 1757).** *"Still open: Q2, whether the cutover
pre-registration is re-ruled (the gate failed power criterion C2: a table 20% better cuts over only 0.53-0.55
of the time), which comes to him only with its own four-step note."*

**R2 check, before raising anything.** Q1 is ruled (B, addendum 1757) and is not re-asked. The pre-registration,
`data/prospecting/cutover_preregistration.md` (written 2026-09-01), says *"changing it after the phase starts is
a KC4-countable re-ruling, not an edit"*. No ruling on Q2 exists in the ledger (grep `R-CL1416` after addendum
1757: none).

**Route (R4), the defect claim with its file and quote.** The claim: the pre-registered rule is underpowered on
criterion (b). Its file: `research/R-CL1416-creation-sole-source.md` section 5, *"(a) is well powered (4,539
cells, 425 on the table), so it is (b) that fails C2"*, from gate `scripts/mc_r_cl1416_1_cutover_rule.py`
(d4d10c95).
- Step 1 (our own cached data) and step 3 (the provenance and its scope) answer it. The pre-registration words
  (b) as *"Edge-screen episodes on each source's candidates that found edge concentration meeting the screen's
  own recorded threshold, divided by episodes run. Measured from the trial registry + edge-screen records."* Gate
  d4d10c95 measured (b) as the timing judge's `final_pass` over judged strategies (its docstring: *"the timing
  judge's BG batches (`judgement_record.reconcile`) for strategies spawned in the window, final_pass over
  judged"*). That is the end of the pipeline, not the edge screen. The loop runs toll gate, then the screen, then
  pilot, holdout and judge (`scripts/loop_background.py` `run_cell_pipeline`: `toll gate` at line 5134, `screen:
  absent` at 5257, `pilot` at 5407, `holdout discipline` at 5451, `judged` at 5618).
- Clause (a) applies: two owners disagree on what (b) is, the pre-registration's words and the gate's
  operationalisation, and that disagreement is the finding. The gate is mine (A11, 2026-12-11). Its step-4
  pre-registration called the inputs a *"Stated proxy"* for the table, but it did not flag the (b) reading as a
  departure from the pre-registration's words. That was a miss, and it is named here.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

Measurement: `research/data/R-CL1416/q2_step1_measure.py`, read-only over the live stores
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/` (`trials/kc4_pool.jsonl`, `loop_state/` judge stores,
`prospecting/targeting_table.json`), window 2026-10-01 to 2026-12-18. Output:
`research/data/R-CL1416/q2_step1_2026-12-18.txt`. Every figure below is quoted from it (derived from data, store
named). Stated proxy (R1): today's table (101 rows, 2026-12-18) stands in for each tick's, as in gate d4d10c95.

### 1.0 Criterion (b), read two ways

| Reading | Incumbent | Table | Per-source N to tell a table 20% better (one-sided, α 0.05, power 0.80) |
|---|---|---|---|
| b_judge, the gate's: timing-judge `final_pass` over judged strategies | 7 of 2,055 (0.0034) | 0 of 180 | **99,346** |
| b_screen, the words: RESOLVED `SCREEN-` episodes, edge present over run, both screen versions | 8,927 of 12,717 (0.702) | 935 of 1,184 (0.790) | **109** |
| b_screen, sign-rule screen only | 8,643 of 11,461 (0.754) | 918 of 1,099 (0.835) | — |
| b_screen, calibrated screen only (CL-22 / R-CL22-1, `p=... edge present at level 0.050`) | 284 of 1,256 (0.226) | 17 of 85 (0.200) | 1,129 |

0 screen episodes in the window are unclassified. The N column uses the normal-approximation two-proportion
formula (Fleiss, Levin and Paik, *Statistical Methods for Rates and Proportions*, 3rd ed. 2003, ch. 4; chosen a
priori as the textbook sample-size formula). It sizes the problem and is not the gate.

**What this shows.** Under the pre-registration's own words, (b) is a high-rate event and the table's N over 79
days (1,184) is about ten times what a 20% difference needs. The power failure of gate d4d10c95 belongs to the
judge reading. At 2,055 judged strategies in 79 days, that reading needs about 99,000 per source, decades of the
loop's current rate.

**A second finding on the way: the screen changed mid-phase.** The calibrated screen (CL-22, R-CL22-1) resolves
its first episodes in December (1,256 in the window, all dated 2026-12). Its present rate is about a third of the
sign rule's (0.226 against 0.754). Both sources ran under both versions on the same days, so the comparison is
within-period. But the version mix differs slightly by source: the calibrated screen is 7.2% of the table's
episodes (85 of 1,184) and 9.9% of the incumbent's (1,256 of 12,717). A pooled rate therefore carries a small mix
effect in the table's favour. Its size is measured in step 4.

### 1.1 Each option, broken alone

**Q-0 — no re-ruling: the pre-registration stands as written, and (b) is measured by its words (screen
episodes), correcting gate d4d10c95's reading.**
- Holds: it changes nothing the pre-registration says, so it is not a KC4-counted re-ruling. It re-opens no
  ruling (Q3, addendum 163; Q1 = B, addendum 1757). Under the words, (b) is powered at our N (1.0).
- Breaks: (i) **Hindsight.** The reading is being chosen after seeing that the table is ABOVE the incumbent
  under it (0.790 against 0.702) and that the judge reading would be uninformative. The defence is structural:
  the words were written on 2026-09-01, and the judge reading was never pre-registered anywhere. It was this
  gate's own operationalisation. Even so, a successor must be able to see that the switch was made AFTER the
  look, so this is stated here and in the ask. (ii) **The mid-phase screen change** (1.0) means "the screen's own
  recorded threshold" is two thresholds within one phase. The words do not say how to pool across a version
  change. (iii) The earlier C2 FAIL result was put to Hussain (addendum 1757). It must be corrected in place by a
  dated note in the earlier note (S6), not dropped silently. (iv) (a)'s measure also moved mid-phase (contract
  note 5.2 (b), release r20261207). That is not Q2's question, but it rides on the same boundary read.

**Q-1 — re-rule: keep the judge reading of (b) and lengthen its window (pool (b) over several phases).**
- Holds: the judge's `final_pass` is closer to "what creation is for" than a screen pass.
- Breaks: (i) At 99,346 per source and about 26 judged strategies a day (2,055 in 79 days), the table's share
  (180 in 79 days) reaches 99,346 in over a century. No window length rescues it. (ii) It is a KC4-counted
  re-ruling of a rule whose words were never the problem.

**Q-2 — re-rule: replace the bare `>=` on (b) with a non-inferiority interval (cut over unless the table is
credibly worse by a margin).**
- Holds: it is S5's and S7-S9's direction (an interval, not two point estimates).
- Breaks: (i) It needs a NEW NUMBER, the margin, in a decision path that moves creation's universe. That is a
  drill step-6 STOP class, and a governance call (S10). (ii) Under the judge reading, an interval around 0 of 180
  is so wide that it passes almost any table, so C1 would fail instead of C2. (iii) Under the screen reading it is
  not needed for power (1.0).

**Q-3 — re-rule: drop (b) and cut over on (a) alone.**
- Breaks: (i) It removes half of Q3's ruled comparison (addendum 163 names both criteria), so it re-opens a
  settled ruling. (ii) (a) alone is the measure the table is currently WORSE on (0.565 against 0.738 at
  2026-12-11, `research/R-CL1416-creation-sole-source.md` section 5).

**Q-4 — Q-0 plus a version-stratified read of (b): each source's (b) is pooled across screen versions with
weights common to both sources (the incumbent's version mix), so a version change cannot favour either source.**
- Holds: it closes Q-0's break (ii) without a new number. The weights are the phase's own episode counts. It
  stays inside the words: "the screen's own recorded threshold" is applied per episode, by the version that ran
  it.
- Breaks: (i) It is an interpretation of "divided by episodes run". A pooled rate is the literal reading, and
  standardising is an addition, so it would be a KC4-counted clarification. It must be put to Hussain as such,
  not slipped in. (ii) Where one source has very few episodes of a version (the table's 85 calibrated), the
  stratified rate leans on a small cell. N per cell is reported.

### 1.2 Step-1 summary (no recommendation yet; that is step 3)

The power failure that Q2 asks about is not a property of the pre-registered rule. It belongs to the reading of
(b) that gate d4d10c95 used, which the pre-registration does not contain. Q-1, Q-2 and Q-3 each break on our
stores, Q-1 fatally. Q-0 and Q-4 survive with stated breaks: hindsight (Q-0 (i)), and the mid-phase screen
change, which Q-4 closes at the cost of a stated clarification.
