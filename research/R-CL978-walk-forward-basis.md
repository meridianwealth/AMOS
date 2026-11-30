# R-CL978: the forward expectation's walk-forward test is still the development figure (F184-FORWARD-EXPECTATION-BASIS)

- **Session:** A6, worktree wt-A6, 2026-11-20.
- **Row:** CL-978 (K05, F184), logged by amos-assistant from live-review batch 6 (vault 07b04a90, door lines 9f1417bf), marked needs-a-ruling: no.
- **Read at:** HEAD f24c219f.
**Four-step: step 1 of 4**

- **State of this note:** IN PROGRESS, before step 1's results (the marker above admits the note under CL-863 while the four steps run). The route, the differential and the classification are done. The four steps (options, research, recommendation, gate) are owed, and nothing is built.

## Route (R4)

**The claim:** `adaptive_apex/research/forward_expectation.py` `Figures.parts` line 136 sets `"walk_forward": self.dev - g`, and line 242 records `"carried_as": {"walk_forward": "dev (the gate's wf = dev)"}`. Since CL-697, though, every judged row carries a measured walk-forward reading, so one of Hussain's five tests is the in-sample development figure counted twice.

**Step 2 (the failing thing's own docstring), and the gate it ships:** `scripts/mc_rl023_forward_expectation.py` line 19 says: *"wf: the walk-forward fold mean: folds INSIDE dev with parameters chosen on all of dev, so its mean is the dev figure (recorded as such)"*. Line 123 has `wf = dev.copy()`. A7's research (`research/R-L023-forward-expectation.md` §1) says the same: *"walk-forward folds: inside dev, with parameters chosen on all of dev, so in-sample."* So "wf = dev" was a TRUE modelling of the walk-forward as it ran on 2026-11-16, not a shortcut.

**Step 3 (provenance and its scope):** CL-697 (F176, RULED f5c169cc) changed the fact the model stood on. The walk-forward now REFITS per fold on its training span only (`adaptive_apex/research/fold_refit.py`, `READING = "walk_forward_refit_plus_holdout"`), with purge and embargo at the maximum holding period. Its fold test windows are now out-of-sample to the selection that traded them. The basis of `wf = dev` has expired. This is the overturned-assumption cause of addendum 411.

**Step 4 (who consumes the value):** `expectation()` writes `eb_hc` into the forward judge's verdicts as T1's forward expectation. The stop-out basis stays frozen (`forward_judge.STOPOUT_BASIS`), and the prediction of record (CL-722 P1, RULED (a)) is the first `measured` verdict row. **No decision reads it today.** But each new strategy's prediction of record is fixed by the figure written now.

**Step 5 (the store that records what happened):** measured on the live judged stores (`forward_expectation.judged_rows`, read only, 2026-11-20 ~18:50Z):
- 6,933 judged rows; 69 carry `sample_reading.reading == "walk_forward_refit_plus_holdout"`; 66 of those carry dev, holdout and a replay (`figures` state `measured`).
- **What the recorded reading IS:** `scripts/loop_background.py` around line 2731 sets `_sample_reading["sharpe_per_bar"] = sharpe(_wr)`, where `_wr = list(_rr.returns)` is the walk-forward out-of-sample returns PLUS the holdout returns, concatenated (`fold_refit.refit_reading`; the record carries `oos_bars` and `holdout_bars` separately). It is per bar, not annualised. **A walk-forward-only Sharpe is not recorded.**
- Medians over the 66, annualised by `sqrt(bars_per_year)`: dev 0.27, walk-forward plus holdout 0.11, holdout -0.04. In two rows `oos_bars = 0` (no fold read), so the reading there is the holdout alone.

**The step that answered:** steps 2 and 3 together. The defect claim survives: the figure's basis expired when CL-697 landed.

**Clause (a), a contradiction between two owners IS the finding.**
- The register row says **needs-a-ruling: no**.
- The ledger says EB_HC is a RULED estimator: *"CL-722 RULED by Hussain, 'a': R-L02-3's option (a), EB_HC as T1's expectation and stop-out basis"* (dated note under addendum 1222). Addendum 1260 BUILT it *"as R-L02-3 (a) ruled"*. The ruled EB_HC is the GATED one, and the gate built `wf = dev`.
- EB_HC's own variance term encodes that: `c_dev = (2 + n_dev/n)/5` counts the dev noise TWICE (dev and wf) and once more through full history. A real walk-forward carries different noise and a different selection bias, so `v`, and with it the shrinkage, changes too. Changing the input is therefore not a transcription: it changes the estimator that was ruled.

## Differential

- **G1: the input is stale; the estimator is right.** Replace `wf` with a walk-forward-only Sharpe, keep `v`. Against: `v` is derived from wf = dev, so the shrinkage would be mis-sized. This is rejected as a whole fix; it is one leg of G2.
- **G2 (taken): the estimator's walk-forward leg, and its noise model, both rest on an expired fact.** A fix needs:
  - (i) a walk-forward-only reading on the row (not recorded today);
  - (ii) EB_HC's `v` re-derived for the new noise structure: the walk-forward's test bars lie inside the dev span (they share market noise with dev) but were traded by fold-selected variants, so they carry no selection on their own window;
  - (iii) a re-gate: A7's gate world gains a real walk-forward. EB_HC with it must be scored against EB_HC with wf = dev and against the other candidates, on MAIN, SPARSE, NOBOUNCE and DECAY.
- **G3 (rejected): use the recorded `sharpe_per_bar` as the walk-forward.** It is walk-forward PLUS holdout. As a fifth test it would count the holdout's noise a third time (holdout, full history and this), which is the same defect moved from dev to the holdout.
- **G4 (rejected): leave it, and correct the docstring.** "the gate's wf = dev" would stay true of the GATE but false of the system, and the row records it as a defect for that reason.

## Classification

**Engineering in substance, but it re-opens a settled ruling.** The change alters the ruled estimator EB_HC (R-L02-3 (a), CL-722): both its fifth input and its variance. The break-test's item *"a settled ruling it re-opens"* applies, and FIX_DRILL step 6 parks such a change for the sitting. So this goes as an ASK (four steps, `R-CL978-1`), not a silent build. Things that lower the stakes, stated for the ask:
- the expectation reaches no decision today (the stop-out basis is frozen);
- the change touches no money, order, universe or compliance;
- it may qualify as a provisional build under ledger 0766b79b; that is the assistant's and Hussain's call, and this note does not decide it.

## Pre-mortem (for any build that follows)

1. The walk-forward-only Sharpe, reconstructed from the concatenated reading and the holdout, is biased. It is recorded rather than reconstructed for exactly that reason.
2. Rows read before the build (holdout-only readings, or `oos_bars = 0`) need a declared fallback. Without one, `figures` silently mixes two definitions of the fifth test.
3. The re-gate shows the real walk-forward does not beat wf = dev in some world (it is noisier with few folds). Then that is the finding, recorded, and the recommendation may be to drop the fifth test's weight rather than swap it.
4. Predictions of record already written stay as they were (P1). The change applies to new verdict rows only, and the version string must change so a reader can tell them apart.

## Owed next (the four steps, in order, each committed alone)

1. **Step 1: options, each broken on our stores.** At least: (a) the walk-forward-only Sharpe recorded and EB_HC re-derived; (b) four tests (drop wf); (c) the concatenated reading used, with the holdout's weight corrected; (d) keep wf = dev and say so in the record.
2. **Step 2: research at the breaks, graded.** Walk-forward versus in-sample as forecasts of out-of-sample Sharpe (Bailey, Borwein, Lopez de Prado and Zhu on backtest overfitting; Lopez de Prado on purged walk-forward; at least one source arguing that walk-forward adds little over a single holdout).
3. **Step 3: a recommendation.**
4. **Step 4: a pre-registration, then the gate,** extending A7's world with a refit walk-forward (each fold's variant chosen on its training bars, read on its test bars inside dev), scored on all four worlds at fixed and fresh seeds.

## 1. Step 1 — every option broken alone on our stores

Session A6, 2026-11-30, at 0708476d. Measured with `research/measure_rcl978_1_options.py` on the live
judged rows, read only. That script is committed with this step, and it measures; it decides nothing.

**The stores, now:**
- 7,067 judged rows. 203 of them carry the replay that `figures` needs (the measured state).
- All 203 carry `sample_reading.reading == "walk_forward_refit_plus_holdout"`. On 2026-11-20 it was
  69 of 6,933.
- Taking the earliest measured row per strategy (the cells EB_HC's prior is fitted on) gives 183
  cells. 27 of them read `oos_bars = 0`, so their reading is the holdout alone.
- **A walk-forward-ONLY Sharpe is recorded on 0 rows.** `sample_reading` carries only the
  concatenation of walk-forward and holdout returns (route step 5).

**The options, each against (d) as shipped, over the 183 cells.** Same prior fit (moments,
`fit_prior`'s rule), same conversion.

| Option | Prior m | tau2 | eb_hc median [IQR] | Cells > 0 | Cells moving > 0.1 vs (d) | Sign flips vs (d) | Spearman vs (d) |
|---|---|---|---|---|---|---|---|
| (d) wf = dev, as shipped | 0.298 | 0.134 | 0.290 [0.148, 0.382] | 159 | — | — | — |
| (b) four tests (wf dropped, v re-weighted) | 0.240 | 0.449 | 0.215 [-0.064, 0.489] | 124 | 120 | 35 | 0.962 |
| (c) wf := the recorded wf+holdout reading | 0.233 | 0.0145 | 0.232 [0.210, 0.244] | 183 | 103 | 24 | 0.946 |
| (a) wf := a walk-forward-only Sharpe | not computable: recorded on 0 rows | | | | | | |

**(d) Keep wf = dev, and say so in the record.**
- **Broken:** it counts the in-sample figure twice (2 of 5 weights).
- On our cells, its prior mean (0.298) is the highest of the three options, and it reads 159 of 183
  cells positive.
- The development Sharpe is the figure most inflated by selection. On the 66 rows of 2026-11-20 the
  medians were dev 0.27, wf+holdout 0.11 and holdout -0.04 (route step 5).
- So (d) holds every new strategy's prediction of record nearer its in-sample figure than the
  measured out-of-sample readings support.
- Its basis expired with CL-697 (route step 3).
- **Holds where:** it re-opens nothing ruled. Today it reaches no decision (route step 4).

**(b) Drop the walk-forward test (four tests).**
- **Broken:** it moves 120 of 183 cells by more than 0.1 and flips the sign of 35.
- It changes the estimator that R-L02-3 (a) ruled, both its tests and its v. That is the settled
  ruling it re-opens, and it is an ask, not a build.
- Its larger tau2 (0.449 against 0.134) shrinks less, so the spread of expectations triples (IQR
  0.55 against 0.23).
- **Holds where:** it uses only figures the rows already carry, and no test is double-counted.

**(c) Use the recorded wf+holdout reading as the walk-forward.**
- **Broken:** the reading contains the holdout's own bars, so the holdout's noise enters H three
  times (holdout, full history, this).
- Carried in v, that collapses tau2 to 0.0145. Every cell is then shrunk to about 0.23 (IQR 0.034),
  and all 183 read positive, which erases the differences between strategies that the estimator
  exists to rank.
- In 27 cells the "walk-forward" is the holdout alone (`oos_bars = 0`).
- This is G3 of the differential, measured.
- **Holds where:** nothing.

**(a) Record a walk-forward-ONLY Sharpe and re-derive EB_HC.**
- **Broken today:** the figure does not exist on any row.
- It needs a change to `scripts/loop_background.py`'s reading (`fold_refit.refit_reading` keeps
  the walk-forward returns before they are concatenated), and new rows to accumulate.
- It needs v re-derived for a reading whose bars lie inside dev but were traded by fold-selected
  variants.
- And it needs a re-gate (differential G2 (iii)).
- Until enough rows carry it, the fifth test needs a declared fallback for older rows (pre-mortem
  2).
- **Holds where:** it is the only option that gives the fifth test the meaning Hussain's five tests
  give it.

**What step 1 settles.**
- (c) is dropped: it cannot be made honest, by the break-test's own rule.
- (d) is the do-nothing baseline, and it is measured as biased toward in-sample.
- (a) and (b) are the live candidates. (a) costs a build plus accumulation time; (b) is available now.
- A combination is the obvious refinement for step 3: (b) now, and (a) when its rows exist.
- The size of the bias in (d) against a TRUE walk-forward cannot be measured on our stores, because
  (a)'s figure is absent (R4 (c): an absence of measurement places no bound). That needs step 4's
  simulation.
