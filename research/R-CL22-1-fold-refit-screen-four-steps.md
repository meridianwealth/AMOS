# R-CL22-1: which screen does a fold's refit re-ask, now the sweep's registered screen is calibrated? Four steps (F08 / CL-22, CL-76, session A8, 2026-12-03)

*Session A8, worktree wt-A8, base 6a92a204. The build this question comes out of is
`research/R-CL22-CL76-calibrated-sweep-screen.md` (CL-22/76: the sweep's registered screen moves from the
coin, `fold_refit.screen`, to `fold_refit.calibrated_screen` -> `screen_core.run_screen`). That build is in
wt-A8, uncommitted. The red it leaves is a ruled test, quoted below, which this note does not edit (R3).*

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

## The question

CL-697 (RULED by Hussain, ledger note f5c169cc under addendum 1231, *"yes with two conditions"*) judges the
sample-size door on walk-forward WITH per-fold refit, and the refit re-asks the pipeline's dev-fitted
selection on each fold's training span: `adaptive_apex/research/fold_refit.py`'s docstring lists *"the
SCREEN: mean log return on position-on days against position-off days, dev only"* among what is re-fit, and
`scripts/loop_background.py` `run_cell_pipeline`'s `_fold_select` re-asks it as
`_s = _fr.screen(series, _pm, _ix, train_dates, warmup=rs.WARMUP)`.

The ruled test `tests/test_cl697_fold_refit.py::test_the_pipeline_keeps_one_copy_of_each_statistic` reads:

> `assert live.count("_fr.screen(") == 2`

With the CL-22/76 build the sweep calls `_fr.calibrated_screen(`, the fold still calls `_fr.screen(`, the
count is 1, and the test is red. The red is real, not a stale literal: the sweep now selects with one
statistic (calibrated, 5% false pass) and the fold re-asks another (the coin). **R-CL22-1: what does a fold's
refit re-ask?**

## 1. Step 1 — each option broken alone on the stores

### The options

* **O1, one calibrated copy, keyed on the parent trial and the fold.** `fold_refit.screen` keeps its coin
  arithmetic for a caller that hands it nothing more (the ruled bit-for-bit test
  `test_the_moved_statistics_are_the_old_arithmetic` pins that), and takes the calibration as a keyword:
  both sites call `_fr.screen(..., calibrate=...)` with the shape, the instrument and the PARENT trial's
  registered id; the fold's seed is the parent id plus the fold index. No new trial is opened: CL-697 rules
  the walk-forward plus holdout *"as one look"*.
* **O2, the fold keeps the coin** (the build as it stands in wt-A8).
* **O3, the fold drops the screen** and re-asks the toll gate, the cost band and the window only.
* **O4, each fold opens its own registered trial** and calls `run_screen` with it.

### The measurement

All on the live tree's stores (`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`), read 2026-12-03.

**M1, what the refit did on the record** (derived from data: `data/loop_state/bg_failures.jsonl`, every row
carrying `sample_reading`; `data/loop_state/bg_passes.jsonl` carries none):

| Read | Value |
|---|---|
| judged cells with a fold reading | 233 (run_on 2026-11-18 to 2026-12-02), 232 with folds |
| intervals | 1d 113, 4h 54, 8h 46, 1h 19, 15m 1 |
| folds | 1,134: 624 selected, 510 dropped |
| drop reasons | infeasible window 295, toll gate 167, **screen 48** |
| the coin's pass rate among folds that reached it | 624 / 672 = **0.929** |
| folds selected per cell (0..5) | 32, 27, 32, 58, 56, 27 |
| training span, bars (min / p25 / median / p75 / max) | 4 / 632 / 1,234 / 2,522 / 9,235 |
| sample-size door | FAILED 215, PASSED 18 |

**M2, each screen on the judged cells' own closes with positions independent of returns** (derived from
data: the 113 daily judged cells above, their real cached closes `data/cache/<SYM>_daily.csv`, each fold's
training span cut at its recorded `train_bars`, positions a seeded on/off chain of mean run 20 bars, so every
pass is a false pass; script `cl22_fold_null.py` in the session scratchpad, run twice, the same figures):

| Screen on a fold's training span | False pass, all folds | False pass, given the dev span passed the SAME screen |
|---|---|---|
| the coin (`fold_refit.screen`) | 268 / 561 = **0.478** | 208 / 270 = 0.770 |
| calibrated, `stretch` (on/off calibrated) | 35 / 561 = **0.062** | 17 / 30 = 0.567 |
| calibrated, `ma_cross` (direction) | 32 / 561 = **0.057** | 8 / 10 = 0.800 |

Refused folds (a span too short for the core): 2 of 561 per calibrated shape. Time: about 0.13 s per
calibrated look, including the read (1,356 looks in 180 s).

**M3, the pool's look count** (derived from data: `research/R-F08-screen-wiring-2026-11-20.md` §3 and the
CL-77 finding in this session's resume note, on `data/trials/kc4_pool.jsonl`): 6,983 looks in the last 30
days. The refit's fold re-asks on the record: 1,134 in 15 days, about 2,270 in 30.

### Each option broken

| Option | Break, measured | What it costs |
|---|---|---|
| **O1** | (a) **Power on short spans**: a fold trains on one sixth to five sixths of the dev span; the calibrated screen needs more evidence than the coin to pass, so a true edge's early folds are dropped more often, the door reads fewer bars, and MinTRL is harder to meet. M2 cannot measure power (real closes carry no planted edge); the simulation must. (b) **Refusals**: 2 of 561 folds (0.4%) refused by the core on length; a refused fold is dropped, as a fold that fails its screen is. (c) **Cost**: at most 5 extra calibrated looks per judged cell, 0.13 s each: at 233 cells in 15 days, about 10 s a day. (d) **The parent trial id on a training-span look**: `run_screen` refuses an empty id because *"a screen without a registered trial id is an uncounted look"*. The fold's look IS counted, inside the parent's one look, by CL-697's ruling; it is never a new hypothesis. | (a) is the open question |
| **O2** | (a) **The refit reads a selection the pipeline does not make**: on null spans the coin admits 0.478 of folds where the sweep's own (calibrated) screen admits 0.057-0.062 (M2), eight times as many. The walk-forward then reads folds that the cell could never have been chosen on. (b) The ruled test stays red (S1), and *"the same one copy of each statistic"* (the comment over `_fold_select`) is false. (c) A fold's dropped reason "screen: absent" reads the coin, which is no longer the screen. | breaks CL-697's ruled design |
| **O3** | (a) **Reopens CL-697's ruling**: the screen is in `RefitReading.record()`'s `"refit"` list and in the ruled docstring; dropping it is a §-level change to a ruled design, not a build. (b) Looser still: on M1, 48 of 672 folds that reached the coin were dropped by it; with no screen they all read. | a settled ruling reopened |
| **O4** | (a) **Over-counted trials**: about 2,270 fold looks a month against 6,983 sweep looks (M3), +33% to the pool's m, every one a training-span look of a hypothesis already counted, so CL-77's phase-end BHY pays for looks that are not hypotheses. (b) The fold trials would be written to the pool and read by KC4's trial count. (c) Its selection outcome is identical to O1's (same statistic, same span), so it buys nothing O1 does not. | over-counts, duplicates O1 |

### Questions left open by the breaks

1. O1's power on a planted edge against O0 (the ruled coin-in-both design): does a calibrated fold screen
   drop so many true-edge folds that the door's true pass falls below what the coin gave? Only a simulation on
   the shipped path can say (the CL-697 gate's own worlds, `scripts/mc_cl697_fold_refit.py`).
2. O2's null false pass at the DOOR, not the fold: the extra null folds it admits may or may not move the
   door's false pass, because the door also needs a positive Sharpe and MinTRL. The simulation reads it.
3. Whether conditioning on the dev pass (M2's right column: 0.57-0.80 under the calibrated screen, small N)
   makes O1's fold selection nearly as permissive as the coin's on cells that reach the judge.

## 2. Step 2 — graded sources, full text, at each break

*Read for this note by a research leg on 2026-12-03. Each quote below was fetched from full text, but the
fetch tool caps a quote at 125 characters, so each is a verbatim FRAGMENT and none is a whole sentence. A
source that only an abstract could be had for is marked NOT USED and carries no weight here.*

| Grade | Source | Depth | Bears on |
|---|---|---|---|
| A | Varma, S. & Simon, R. (2006), "Bias in error estimation when using cross-validation for model selection", *BMC Bioinformatics* 7:91 (full text via Europe PMC, PMC1397873) | full text | O1 against O2 and O3 |
| A | Wainer, J. & Cawley, G. (2021), "Nested cross-validation when selecting classifiers is overzealous for most practical applications", *Expert Systems with Applications* (arXiv 1809.09446, full text via ar5iv) | full text; **argues the other way** | O3 |
| — | Cawley, G.C. & Talbot, N.L.C. (2010), *JMLR* 11:2079-2107 | abstract-only, NOT USED (the PDF was not readable) | — |
| — | Ambroise, C. & McLachlan, G.J. (2002), *PNAS* 99(10):6562-6566 | abstract-only, NOT USED (fetch refused: 403/500/captcha) | — |

### At the breaks of O2 and O3: a refit that does not repeat the selection

Varma & Simon, Conclusion: *"requires that all steps of the algorithm, including classifier parameter tuning, be repeated in each CV loop"*.
Their abstract's Conclusion: *"A nested CV procedure provides an almost unbiased estimate of the true error."*
On null data, with the selection left outside the loop: *"less than 30% on 38% of "null" data-sets"* (Abstract, Results).
The conditions: classes identical (true error 50%), about 1,000 simulated sets of 40 samples, shrunken
centroids and SVM tuned by 10-fold CV.

**What it settles here:** the rule is that the SAME steps are repeated. O2 repeats a different step, a
screen eight times looser on our nulls (step 1, M2), and O3 repeats none. **What it does not settle:** the
paper's selection is a classifier's tuning on iid samples, not a keep/drop significance screen on a
walk-forward. It never tests a looser rule inside the loop, only none against the same rule. On O2,
then, it gives a rule and not a measurement.

### At the break of O3: the source that argues the other way

Wainer & Cawley, abstract: *"for all practical purposes, of similar quality to that selected via nested cross-validation"*, *"provided the learning algorithms have relatively few hyperparameters to be optimised."*
And §1.1: *"Notice that for the purpose of algorithm selection the positive bias of the flat procedure is not itself a problem"*.
§1.2: *"Essentially nested cross-validation estimates the performance of the full procedure used to generate the final model"*.

**What it settles here:** the counter-argument is about CHOOSING an algorithm, and its own §1.1 says the
flat procedure's bias survives in the performance estimate. CL-697's door is a performance estimate: it is
the sample-size door's MinTRL read on the walk-forward plus the holdout. The paper therefore argues for O3
only where the estimate does not matter, and here the estimate is the thing used. It does not touch O2.
The figure the leg reported from its Table 2 (a mean gain over the threshold of irrelevance of about
-0.004, across 115 datasets and 12 classifiers) is a summary, not a quote, and is not relied on.

### At the break of O1: power on short spans

None of the sources read measures a screen's power when it is re-run on nested training spans of a
walk-forward. That stays step 1's Question 1, for the simulation (step 4) on the shipped path.

### At the break of O4: over-counted looks

The CL-77 ruling (BHY at phase end, built in `look_ledger`) counts registered looks, and step 1's M3 is
the measurement. No external source is needed: O4 selects exactly as O1 does and adds looks that are not
hypotheses.

### What the sources give each option

* **O1:** the rule the A source states ("all steps ... repeated"). Its power cost is unmeasured: E, for the
  simulation.
* **O2:** against the rule. Untested by any source read. Step 1's M2 measures the gap on our own nulls.
* **O3:** argued for by the other-way source only for model choice, which is not our use. Against the rule
  for an estimate.
* **O4:** no source bears on it. It is dominated by O1 on step 1's own measurement.
