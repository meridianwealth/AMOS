# R-CL22-1: which screen does a fold's refit re-ask, now the sweep's registered screen is calibrated? Four steps (F08 / CL-22, CL-76, session A8, 2026-12-03)

*Session A8, worktree wt-A8, base 6a92a204. The build this question comes out of is
`research/R-CL22-CL76-calibrated-sweep-screen.md` (CL-22/76: the sweep's registered screen moves from the
coin, `fold_refit.screen`, to `fold_refit.calibrated_screen` -> `screen_core.run_screen`). That build is in
wt-A8, uncommitted. The red it leaves is a ruled test, quoted below, which this note does not edit (R3).*

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

**Four-step: step 4 of 4 (pre-registration)**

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

## 3. Step 3 — refine, and the recommendation

### Dropped, with the step that dropped them

* **O4** is dropped at step 1. Its selection is O1's (same statistic, same span, same level). Its only
  difference is about 2,270 extra registered looks a month (+33% to m, M3), and those looks are not
  hypotheses. It costs CL-77 power and buys nothing.
* **O3** is not dropped from the simulation, because only the simulation measures its estimate. It is
  dropped as a CANDIDATE at step 2: it reopens CL-697's ruled refit list, and the one source arguing for it
  argues about model choice, which is not our use.

### Kept, refined

* **O1, refined to one function.** `fold_refit.screen` stays the coin for a caller that hands it nothing
  more. That keeps the ruled bit-for-bit test (`test_the_moved_statistics_are_the_old_arithmetic`), the
  CL-697 gate (`scripts/mc_cl697_fold_refit.py`, which calls `fr.screen` bare) and every committed record
  reproducible. It gains a keyword `calibrate`, a small frozen record of the shape, the instrument, the
  parent trial id, the total bars, the holdout's thinness, the marks held and a `look` suffix. When it is
  given, `screen` returns the calibrated reading through `calibrated_screen`. Both sites in
  `run_cell_pipeline` call `_fr.screen(..., calibrate=...)`: the sweep with the trial's own id, and the
  fold with the same parent id plus `#fold<k>` for the seed only. **No new trial is opened** for a fold
  (CL-697: *"as one look"*). The ruled test's `live.count("_fr.screen(") == 2` then holds BECAUSE both sites
  call one copy with one statistic, which is the test's own sentence. No literal is satisfied while the
  meaning fails.
* **The refine adds no option.** O1-as-one-function selects exactly as O1 does, so step 1's breaks carry
  over to it unchanged. It is a placement of O1, not a new arm.

### The recommendation

**O1, as one function.** Reason, from steps 1 and 2: it is the only option that re-asks the SAME selection
(Varma & Simon: *"all steps ... be repeated in each CV loop"*). O2 re-asks a screen that admits 0.478 of our
null fold spans where the pipeline's screen admits 0.057-0.062 (M2). O3 reopens a ruling, and its one
supporter is out of scope. O4 over-counts. **Its open cost is power** (step 1, Question 1): the simulation
measures it, and a significant loss is reported to Hussain as the finding, never fixed by loosening the
fold's screen.

### The criteria's form, fixed now, before any prediction

Arms on the same worlds:
* **O0**, coin outer and coin folds: CL-697 as ruled, the reference.
* **O1**, calibrated outer and calibrated folds keyed on the parent plus the fold.
* **O2**, calibrated outer and coin folds.
* **O3**, calibrated outer and no fold screen.

* **C1, deciding, O1's honesty:** O1's door false pass among judge-reaching NULL cells is at or below the
  upper end of the binomial 99% band of 0.05 at its judge-reaching count. It is ONE-sided, chosen a priori
  and stated now: a door that passes nulls less often than 5% is conservative, not dishonest. CL-697's
  two-sided form read RED on conservatism (WFR 0.028, `artifacts/mc_cl697_fold_refit.json`) and the ruling
  stood. Pooled over all null worlds, one cell per world.
* **C2, deciding whether O1's power cost goes to Hussain as a loss:** on the EDGE cells that reach the judge
  (the same cells for O1 and O2, whose outer screens are identical), O1's door pass is not significantly
  below O2's: an exact two-sided McNemar test on the discordant pairs, p > 0.01, or O1 >= O2. A C2 failure
  does NOT change the recommendation (O2 is against the rule). It is reported with its size, as the
  finding. Pooled.
* **C3, reported, never graded:** the null false pass and the edge pass of O0, O2 and O3, and every arm's
  judge-reaching counts.
* **Plant (R24):** `--plant-peek-fold`. O1's fold selector is also handed its own test span, as CL-697's
  gate plants it, and C1 must breach (RED).

## 4. Step 4 — pre-registration

*Committed before any gate code is written or run. The gate, `scripts/mc_cl22_fold_screen.py`, is
committed ALONE after this section and before any scored run.*

**The gate runs the shipped path:**
* `fold_refit.screen` (the coin);
* `fold_refit.calibrated_screen` (the CL-22/76 build in wt-A8, which O1's `screen(calibrate=...)` delegates
  to);
* `fold_refit.refit_reading`, `fold_refit.max_hold_bars` and `fold_refit.capture_per_trip`;
* `station_doors.build`;
* `deflated_sharpe.minimum_track_record_length`.

**Worlds: CL-697's gate's own, unchanged** (`scripts/mc_cl697_fold_refit.py`, a priori there):
* T = 4,032 daily bars of Student-t(5) shocks, sigma 0.01, with AR(1) phi = 0 (NULL) or 0.08 (EDGE);
* labels alternate every 25 bars;
* the long-only momentum rule over the grid N in {3, 10, 20, 40, 60}, with candidate N = 20;
* cost 0.001, toll multiple 1.0, window need 100 bars;
* purge = embargo = `max_hold_bars`.

The calibrated screen reads the rule as shape `trend` (the direction statistic, the rule being a momentum
sign).

**Counts and seeds:** NULL 6,000 worlds and EDGE 1,500 worlds, CL-697's counts (a priori). The fixed seed is
20261203 and the fresh seed 20261204.

**Arms** (the same world for all four):
* **O0**: coin outer, coin folds.
* **O1**: calibrated outer (trial id `CL22G-<world>`), calibrated folds (trial id `CL22G-<world>#fold<k>`, the
  seed only).
* **O2**: calibrated outer, coin folds.
* **O3**: calibrated outer, no fold screen.

The fold selector is otherwise CL-697's gate's: window, then toll, then screen. A cell reaches the judge
only where its OWN arm's outer selection passes on the full development span.

**Door:** pass iff the walk-forward-plus-holdout Sharpe is > 0 and MinTRL at 95% is <= the observations, as
`judge_survivor` computes it.

**Criteria** (step 3's, unchanged):
* **C1:** O1's null door false pass is at most the upper end of the binomial 99% band of 0.05 at O1's
  null judge-reaching count.
* **C2:** on the EDGE cells reaching the judge under the calibrated outer screen (O1 and O2 share them):
  exact two-sided McNemar on the discordant pairs, p > 0.01, or O1's pass count >= O2's.
* **C3:** reported only.

GREEN = C1 and C2. A C2 failure alone is the reported power finding: the gate exits 2, not 1.
**Plant:** `--plant-peek-fold`. O1's fold selector also reads its own test span, and C1 must breach: exit 1.

**Deciding inputs:** null_reach_O1, edge_reach_cal
Each is counted by its arm's outer selection, with no door scored, and handed to
`prereg_feasibility.require_inputs` as a `times_entry` BEFORE any door is scored. The floor is 1. No higher
minimum is declared.

**Prediction, written now:**
* C1 holds. The calibrated outer screen admits about 5% of nulls, and the door's MinTRL is conservative, as
  CL-697's 0.028 was.
* C2 is uncertain. A calibrated fold screen on one sixth of the dev span may drop early folds of a real
  edge.

## 5. Step 4 — results, against the pre-registration a9eb9043

**Runs.**
* The gate is `scripts/mc_cl22_fold_screen.py` at 5fb5e240, committed alone after a9eb9043 and unedited
  since.
* The fixed seed (20261203) is recorded at `artifacts/mc_cl22_fold_screen.json`.
* The fresh seed (20261204) is at `artifacts/mc_cl22_fold_screen_seed20261204.json`.
* The plant (`--plant-peek-fold`, seed 20261203) is at `artifacts/mc_cl22_fold_screen_plant_peek_fold.json`.
* Feasibility was read before scoring in all three: FEASIBLE, with null_reach_O1 at 180 / 164 / 180 and
  edge_reach_cal at 180 / 165 / 180.
* The runs imported `fold_refit` as it stood when they started: the CL-22/76 `calibrated_screen`, before the
  O1 build's `Calibration`. A fold's seed there is the hash of `CL22G-<w>#fold<k>`, which is the hash the
  build's `trial_id + look` gives, so the fold readings are the build's.

| | Fixed 20261203 | Fresh 20261204 | Plant, peek-fold |
|---|---|---|---|
| judge-reaching null cells, coin outer / calibrated outer | 1,190 / 180 | 1,141 / 164 | 1,190 / 180 |
| **C1**: O1 null door false pass (band upper) | **0.017** (0.094) HOLDS | **0.037** (0.098) HOLDS | 0.072 (0.094) holds: **the plant did NOT breach** |
| null false pass, O0 / O2 / O3 | 0.033 / 0.022 / 0.022 | 0.035 / 0.049 / 0.049 | 0.033 / 0.022 / 0.022 |
| judge-reaching edge cells, coin / calibrated outer | 641 / 180 | 613 / 165 | 641 / 180 |
| **C2**: edge door passes, O1 vs O2 (discordant pairs O1-only / O2-only, exact McNemar p) | 24 vs 32 (5 / 13, p 0.096) HOLDS | 21 vs 32 (6 / 17, p 0.035) HOLDS | 44 vs 32 |
| edge door passes of 1,500 worlds, O0 / O1 / O2 / O3 | 86 / 24 / 32 / 34 | 96 / 21 / 32 / 34 | — |
| verdict | GREEN | GREEN | GREEN: **the R24 red leg FAILED** |

### What the results say, in plain terms

1. **C1 holds on both seeds.** O1, the recommendation, passes nulls at the door at 0.017 and 0.037, under
   the ruled 5%. The selection it reads is the one the pipeline makes.
2. **C2 holds on both seeds, so O1's power cost is not significant at the pre-registered 1%.** The cost is
   the same direction on both seeds, though: O1 passes 24 and 21 edge cells where O2 passes 32 and 32.
   Pooled as a description only (the criterion is per seed), the discordant pairs are 11 against 30.
   **Reported to Hussain as the finding**, as step 3 committed: re-asking the calibrated screen on a fold's
   training span drops about a quarter to a third of the edge cells that the coin's folds would have
   passed. That is the price of re-asking the same selection, and it is not repaired by loosening the
   fold's screen (O2 is against the rule, step 2).
3. **THE PLANT DID NOT GO RED. This is a defect of the gate, recorded and not repaired here.** Handing O1's
   fold its own test span raised O1's null false pass fourfold (0.017 to 0.072, 3 to 13 of 180). That stayed
   under the one-sided 99% band's upper end at n = 180 (0.094). C1, at this many judge-reaching nulls, cannot
   tell a peeking fold from an honest one. So C1's GREEN shows O1 is not grossly miscalibrated; it does not
   show that O1 is free of a 4x leak.
   * The cause is the calibrated outer screen. It admits about 3% of null worlds (180 of 6,000), where the
     coin admitted about 20%. CL-697's gate had 1,673 judge-reaching nulls for the same plant, and this one
     has 180.
   * **What would make it honest:** about ten times the null worlds, around 60,000 (60 to 90 CPU-minutes at
     the measured rate). Or a pre-registered C1 read on the FOLD reading's own false-pass rate, which every
     null world gives whether or not it reaches the judge.
   * Either is a new pre-registration, never an edit of this gate (G1). It is raised in the addendum as
     owed, and it does not hold the build. The plant moves the right way and by a large amount, and O1 is
     the only option that re-asks the ruled selection.
4. **The larger move is CL-22/76's, not R-CL22-1's.** The calibrated outer screen cuts the edge cells that
   reach the judge from 641 to 180. End to end, O0 (the coin everywhere) passes 86 edge cells and O1 passes
   24. Most of that is the outer screen doing its ruled job: the coin's null false pass at the outer step
   was about 20% of worlds. It is stated here so that a reader does not attribute it to the fold.

**Agreement:**
* **Agree:** the ledger (CL-697: *"as one look"*, the screen in the refit list), the A source (Varma & Simon:
  the same steps in each loop), the store measurement (M2: the coin admits 8x the calibrated screen's null
  fold spans) and the simulation (C1 holds for O1 on both seeds) all point to O1.
* **Disagree:** the simulation's power reading. O1 is below O2 on both seeds, not significantly at 1%. And
  the gate's own plant did not breach: the simulation is too small to certify O1 against a 4x leak, which
  the step 1 breaks did not anticipate.

**Recommendation, unchanged: O1**, built PROVISIONAL. Owed:
* (1) a pre-registered re-run with C1 read with enough nulls to catch the plant (step 3's form, new seeds);
* (2) the power finding, put to Hussain with its size;
* (3) the stage re-score of CL-697's own gate once the coin is gone from both sites.
  Re-scoring that gate as committed reads the coin, so the re-score is (1).

**Simulation leg:** scripts/mc_cl22_fold_screen.py

## 6. Step 4 — the leak check's pre-registration (owed item (1); R-CL22-1 HELD, addendum 1609)

*Session A8, worktree wt-A8, 2026-12-07, base 0ba5bb7e. This is the leak check Hussain held R-CL22-1 for (ledger
addendum 1609, item 11: "hold until the check is done as we may need to rearrange certain things for creation to
work properly"). It is a NEW pre-registration. Gate 5fb5e240 and its three records stand unedited. This section
is committed ALONE. The new gate, `scripts/mc_cl22_fold_leak.py`, is committed alone after it and before any
scored run.*

### Why the first gate could not answer, and what this one changes

Section 5 recorded the defect. At 180 judge-reaching null cells, C1's one-sided 99% band reaches 0.094. The
peek-fold plant moved O1's null false pass from 0.017 to 0.072 and stayed inside that band. Two changes, each
chosen a priori:

* **Ten times the null worlds, 60,000.** This is the figure presented to Hussain at the hold. At the first gate's
  reach rate (180 of 6,000, 3.0%) it gives about 1,800 judge-reaching cells, where the band's upper end is
  0.064 (computed now: `binom.ppf(0.995, 1800, 0.05) / 1800`). The plant's 0.072 measured at n = 180 has a
  95% interval of roughly 0.04 to 0.12, so this change alone may still miss it. That is why the second change
  is the deciding one.
* **A paired leak test against O3, deciding.** C1 asks whether O1 passes nulls more than 5% of the time. That
  is a calibration test, and it is weak against a leak, because an honest O1 runs well under 5% (0.017 and
  0.037). The leak question is a different one: does O1's fold selection carry information from the test span?
  **O3** is the same world, the same outer screen and the same folds with NO fold screen. It cannot leak
  through fold selection, because it selects nothing.
  * Under the null, the world's shocks are iid Student-t with phi = 0, and purge = embargo = `max_hold_bars`.
    So a fold selector that reads only its training span decides independently of that fold's test returns.
    It can change which folds trade, but in expectation it cannot raise the test returns.
  * A selector that reads its test span (the plant) decides WITH them, and that shows up as O1 passing nulls
    that O3 fails.
  * The reasoning is chosen a priori. One limit is stated with it: fewer trading folds give fewer
    observations, and MinTRL then demands a higher Sharpe, so honest selection should if anything lower O1
    against O3. Section 5 measured O1 0.017 against O3 0.022, and 0.037 against 0.049.

### The pre-registration

**The gate runs the shipped path**, as section 4 lists it, and imports the first gate's world, selector and door
functions unchanged (`scripts/mc_cl22_fold_screen.py` at 5fb5e240): `fold_refit.calibrated_screen` with
shape `trend`, `fold_refit.refit_reading`, `fold_refit.max_hold_bars`, `fold_refit.capture_per_trip`,
`station_doors.build` and `deflated_sharpe.minimum_track_record_length`.
* **Worlds:** CL-697's gate's NULL worlds, unchanged (section 4).
* **Count:** 60,000 NULL worlds. No EDGE worlds: the power finding (section 5, C2) is already measured and
  reported, and is not what was held.
* **Seeds:** fixed 20261207, fresh 20261208. Both are new: neither seed of the first gate is reused, so no
  held-out world is read twice.
* **Arms:**
  * **O1**, calibrated outer screen (trial `CL22G-<w>`) and calibrated fold screens (`CL22G-<w>#fold<k>`).
  * **O3**, calibrated outer screen and no fold screen.
  * Both are the first gate's functions.
* **Reaching the judge:** a null cell reaches the judge only where its calibrated outer screen passes on the
  full development span, which is the same set for O1 and O3.
* **Door:** as section 4.
* **Parallelism:** the worlds may be spread over worker processes. Each world's seed is its own SeedSequence
  child, as in the first gate, so the result does not depend on the number of workers. This is stated so that
  a run with a different worker count is read as the same run.

**Criteria:**
* **C1 (deciding):** O1's null door false pass is at most the upper end of the binomial 99% band of 0.05 at
  O1's judge-reaching count. One-sided, as in section 4.
* **C4 (deciding, the leak):** on the judge-reaching null cells, count the cells where O1 passes and O3 fails
  (b) and the cells where O3 passes and O1 fails (c). The test is an exact ONE-sided McNemar test, binomial
  P(X >= b | b + c, 0.5). C4 HOLDS when p > 0.01. It also holds when b + c = 0.
* **C3 (reported, never graded):** O1's and O3's null pass counts and rates, b, c and the reach count.

**Verdict:**
* GREEN = C1 and C4 both hold, exit 0.
* RED = either fails, exit 1.
* INFEASIBLE = exit 3, as below.

**Plant (R24), the red leg:** `--plant-peek-fold`, the first gate's plant unchanged: O1's fold selector also
reads its own test span.
* It must go RED through C4. A plant that does not breach C4 makes the gate BLIND. A blind gate gives no
  verdict on R-CL22-1, and that would be reported as the finding, never repaired by editing this gate.
* The plant runs on the fixed seed only.

**Deciding inputs:** null_reach_O1. It is counted from the outer selection alone, with no door scored, and
handed to `prereg_feasibility.require_inputs` as a `times_entry` before any door is scored.
* **Declared minimum: 1,000.** Chosen a priori: at n = 1,000 the band's upper end is 0.069, below the plant's
  measured 0.072. Below that, C1 cannot see the plant even at its point estimate, and the gate exits
  INFEASIBLE.

**Prediction, written now:**
* C1 holds, and O1's false pass is about 0.02 to 0.04, as on the first gate.
* C4 holds, with b no larger than c (honest selection lowers O1 against O3).
* The plant breaches C4 with p well under 0.01. At the first gate's rates, about 130 O1-only against about 40
  O3-only cells at n = 1,800.
* What would change the recommendation: a GREEN gate whose plant breaches leaves O1 standing, and the ask goes
  to Hussain again after the break-test. An unplanted C4 failure means O1's fold screen leaks through a path
  the selector code does not show. That is a defect claim, routed through R4 before anything else. A BLIND
  gate means the leak question stays open, and R-CL22-1 stays held.

## 7. Step 4 — the leak check's results, against the pre-registration 8b518da4

**Runs.**
* The gate is `scripts/mc_cl22_fold_leak.py`. It was committed alone at 6386cbaf, after 8b518da4.
* d974e03a changed one thing: the default worker count, capped at 24. The first launch of all three runs
  died at process-pool creation ("max_workers must be <= 61", a default of 62 on 64 CPUs) before any world
  was read. No criterion, count, seed or arm changed.
* All three scored runs used 24 workers, on 2026-12-07, 10:18 to 10:34Z.
* Records:
  * fixed seed 20261207: `artifacts/mc_cl22_fold_leak.json`;
  * fresh seed 20261208: `artifacts/mc_cl22_fold_leak_seed20261208.json`;
  * plant: `artifacts/mc_cl22_fold_leak_plant_peek_fold_seed20261207.json`.
* Feasibility was read before any door was scored in all three. It read FEASIBLE, with null_reach_O1 at
  1,706, 1,592 and 1,706 against the declared minimum of 1,000.

| | Fixed 20261207 | Fresh 20261208 | Plant, peek-fold (20261207) |
|---|---|---|---|
| judge-reaching null cells (of 60,000) | 1,706 | 1,592 | 1,706 |
| **C1**: O1 null door false pass (band upper) | **0.035** (0.064) HOLDS | **0.035** (0.065) HOLDS | **0.069** (0.064) BREACHED |
| O3 null door false pass | 0.045 | 0.048 | 0.045 |
| **C4**: O1-only / O3-only (one-sided exact McNemar p) | 18 / 36 (0.995) HOLDS | 21 / 41 (0.996) HOLDS | **64 / 23 (6.3e-6) BREACHED** |
| verdict (exit) | **GREEN** (0) | **GREEN** (0) | **RED** (1): the red leg holds, the gate is NOT blind |

### What the results say, in plain terms

1. **O1's fold screen does not leak, as far as a gate that can see the planted leak can tell.**
   * On both seeds, O1 passes FEWER null cells than O3 (18 against 36, and 21 against 41), on the same cells.
     O3 is the arm with no fold screen at all.
   * The planted leak reverses that: 64 against 23, at p = 6.3e-6. C4 tells a peeking fold from an honest one
     with a wide margin.
   * C1 also catches the plant now (0.069 against a band of 0.064), but only just. The paired test is the
     reason this gate can answer where section 5's could not.
2. **O1's null false pass is 0.035 on both seeds,** under the ruled 5% and inside the band.
3. **Against the predictions written at 8b518da4:**
   * C1 held at 0.035, inside the predicted 0.02 to 0.04.
   * C4 held with b below c, as predicted.
   * The plant breached C4 at p well under 0.01, as predicted. The counts were smaller than predicted: 64
     against 23, where about 130 against 40 was forecast. That forecast scaled pass RATES into DISCORDANT
     counts, and most passes are concordant. The verdict does not depend on it.

### Break-test before adopting (drill step 14)

* **Reused holdout.** Both seeds are new. One disclosure: a `--quick` smoke test on 20261207 before the scored
  runs read the first 600 of that seed's 60,000 worlds (0 door passes in either arm). The fresh seed was
  never read before its scored run, and it agrees.
* **Hindsight labels.** None. Null worlds are null by construction (phi = 0).
* **Small N per cell.** 1,706 and 1,592 judge-reaching cells, above the declared 1,000. The red leg breached
  at p = 6.3e-6.
* **Uncounted trials, all listed:**
  * one launch that read no world;
  * two `--quick` smoke tests, seed 99 at 1 and at 8 workers (identical output);
  * one `--quick` smoke test on 20261207 (above);
  * the three scored runs.
  * No criterion was chosen or changed after any of them.
* **Cost differences.** None between the arms: both pay CL-697's cost of 0.001 on the same worlds.
* **A settled ruling it re-opens.** None. CL-697's *"as one look"* stands: the fold reuses its parent's trial
  id with a `#fold<k>` seed suffix and opens no trial. No figure in a decision path moves.
* **An existing module it duplicates.** None. The gate imports the first gate's world, selectors, plant and
  door unchanged, and adds only the C4 count and the worker pool.
* **Scope, stated as a limit.**
  * The worlds are iid Student-t, so this shows O1 does not leak THROUGH ITS SELECTOR CODE, with purge and
    embargo as built.
  * It does not test leakage through serial dependence longer than the purge in a real series. That is
    `max_hold_bars`' question, and CL-697's gate's.
  * O3's role as the no-leak reference rests on the a-priori argument of section 6.

**Agreement:**
* **Agree:** the ledger (CL-697's refit list, *"as one look"*), the A source (Varma & Simon, the same steps in
  each loop), the store measurement (section 1's M2) and now a simulation able to see a leak of the planted
  size all point to O1, and O1 does not leak.
* **Disagree, still open:** the power reading. Section 5's C2 found O1 passing a quarter to a third fewer edge
  cells than O2, not significant at 1%. This check did not re-measure it, and it goes to Hussain with its size
  as section 5 committed.

**Recommendation, unchanged: O1**, built PROVISIONAL at 7b1b7ae4. Owed item (1) of section 5 is DONE. Owed
item (2) is the power finding, put to Hussain with the ask. Owed item (3), the re-score of CL-697's gate with
the coin gone from both sites, is this gate's C1 and C4 on the shipped calibrated path. R-CL22-1 is ready to
be asked again.

**Simulation leg:** scripts/mc_cl22_fold_leak.py

## 8. Step 4 — the leak check's replication pre-registration (a form defect in section 6, repaired forward)

*Session A8, worktree wt-A8, 2026-12-07. Committed ALONE, before the gate is pointed at it and before any
run on its seeds.*

**Why this section exists.** `tools/ask_readiness.py` F2 (R-CL951-1 o4e, ratified in ledger addendum 1542)
reads a pre-registration's deciding inputs from its one `Deciding inputs:` line, as a comma list. Section 6's
line ran on into prose ("null_reach_O1. It is counted from the outer selection alone, with no door scored,
and"), so F2 read three declared inputs where the records name one, and the note reads NOT READY. The meaning
was never ambiguous: the records' block names `null_reach_O1` alone. But section 6 stands as committed at
8b518da4 and is not edited after its results. So the leak check is replicated forward, under a line that
reads as declared, on seeds nobody has read.

**Everything is section 6's, unchanged:** the shipped path, the 60,000 NULL worlds, the arms O1 and O3, the
door, C1, C4, the verdict rule, the plant and its BLIND rule, the declared minimum of 1,000 and its basis, and
the predictions. Only three things change:
* **Seeds:** fixed 20261209, fresh 20261210. The plant runs on 20261209. All are new, and none has been read.
* **The gate:** `scripts/mc_cl22_fold_leak.py` gains this section's seeds in its R24 literal, names this
  section as its pre-registration, and changes nothing else. It is committed alone after this section.
* **Sections 6 and 7 stand as a first run.** If this replication disagrees with them, the disagreement is the
  finding and is reported. Neither run is preferred.

**Deciding inputs:** null_reach_O1

It is counted from the outer selection alone, with no door scored, and handed to
`prereg_feasibility.require_inputs` as a `times_entry` with the declared minimum of 1,000, before any door is
scored.

## 9. Step 4 — the replication's results, against the pre-registration 6ee91395

**Runs.**
* The gate is `scripts/mc_cl22_fold_leak.py` at 2ace18e2, committed alone after 6ee91395.
* 24 workers, 2026-12-07, 10:46 to 11:01Z. No smoke test or other run touched these seeds before the scored
  runs.
* Records:
  * fixed seed 20261209: `artifacts/mc_cl22_fold_leak_seed20261209.json`;
  * fresh seed 20261210: `artifacts/mc_cl22_fold_leak_seed20261210.json`;
  * plant: `artifacts/mc_cl22_fold_leak_plant_peek_fold_seed20261209.json`.
* Feasibility was read before any door in all three: FEASIBLE, with null_reach_O1 at 1,595, 1,672 and 1,595
  against the minimum of 1,000.

| | Fixed 20261209 | Fresh 20261210 | Plant, peek-fold (20261209) |
|---|---|---|---|
| judge-reaching null cells (of 60,000) | 1,595 | 1,672 | 1,595 |
| **C1**: O1 null door false pass (band upper) | **0.038** (0.065) HOLDS | **0.033** (0.064) HOLDS | **0.070** (0.065) BREACHED |
| O3 null door false pass | 0.051 | 0.049 | 0.051 |
| **C4**: O1-only / O3-only (one-sided exact McNemar p) | 23 / 45 (0.998) HOLDS | 23 / 50 (1.000) HOLDS | **62 / 32 (0.0013) BREACHED** |
| verdict (exit) | **GREEN** (0) | **GREEN** (0) | **RED** (1): not blind |

### What the replication says

* **It agrees with the first run (section 7) on every reading.**
  * O1 passes nulls at 0.033 to 0.038, against 0.035 on both of the first seeds.
  * On every one of the four seeds, O1 passes FEWER nulls than O3 on the same cells.
  * The plant breaches both criteria on both of its seeds.
* **The plant's margin on C4 is narrower here:** p = 0.0013, against 6.3e-6 in section 7. Both are under the
  0.01 line. Stated so that nobody reads the gate as having a wide margin on every seed.
* **The break-test of section 7 carries over unchanged.** The one item that changes is reused holdout: none,
  because these seeds were read by no smoke test.
* **The F2 form defect of section 6 is repaired by this section's declaration line.** No figure depended on it.

**Agreement:** section 7's agreement stands, and two independent seed pairs now support it. **Disagreement,
still open:** the power reading of section 5 (O1 passes a quarter to a third fewer edge cells than O2, not
significant at 1%), which goes to Hussain with the ask.

**Recommendation, unchanged: O1**, built PROVISIONAL at 7b1b7ae4. The leak check Hussain held R-CL22-1 for is
done (addendum 1609), and R-CL22-1 is ready to be asked again.

**Simulation leg:** scripts/mc_cl22_fold_leak.py
