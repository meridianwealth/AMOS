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
