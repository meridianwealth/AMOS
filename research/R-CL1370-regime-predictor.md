# R-CL1370 — one regime predictor (F11 / CL-1370, CL-04; session A1, 2026-12-10)

The build note for the regime predictor. The sizing question it sits beside has its own four steps in
`research/R-CL04-regime-sizing-multipliers.md` sections 15 to 19; this note cites them and does not
repeat them.

**Asked by Hussain, 2026-12-10 (verbatim, relayed by amos-assistant):** "but then we're checking
something wrong as ive created a regime decay monitor along with the estimator", and "yes and can we
make sure by the end of it we have on module where those two components are folded in as thats what
makes it the regime predictor".

## Route (R4)

**The claim, with its file and its quote.** No module answers "what regime, how fragile, what next" in
one call. `adaptive_apex/runtime/regime_exit.py`, its own docstring: *"Its designed DECISION consumer is
still absent and is not engineering's to supply"*; `adaptive_apex/runtime/regime_forecast.py`:
*"`RegimeForecaster` takes its inputs as ARGUMENTS, not as constructor-wired collaborators"*, and the
caller composing them is `scripts/cross_asset_loop.py` `fragility_fields`, which calls
`ExitMonitor.assess` twice, `HorizonClimatology.forecast` and `AlignedForecaster.forecast` by hand.

- Step 1, our own cached data: the live log `data/loop_state/cross_asset_regime_calls.jsonl` holds the
  composition's answers; nothing else on the tree writes a fragility field (grep of `p_exit_within_5`
  over `adaptive_apex/`, `scripts/`).
- Step 2, the failing thing's docstring: quoted above; the module says its three components are
  "USABLE SEPARATELY" and composes only detection + decay + transitions, with no estimator call.
- Step 4, who consumes the value: `cross_asset_loop` (a recorder) and the shadow record; no sizing
  consumer, by the 2026-08-19 ruling's unruled half. **Answered at step 4**: the composition exists
  only inside one script.

## Differential

- **G1 — a missing composer.** The components work; nothing folds them. Evidence for: the only
  composition is in a script, and each consumer would have to repeat it. Evidence against: none found.
- **G2 — a defective component.** The labeller lags and flickers (R02 depth item 3.8) and the ruled
  forecaster loses to climatology (CL-05). These are real, measured and recorded on their own rows
  (CL-1194, CL-05); a composer does not fix them, and fixing them does not give a composer. Separated
  by: CL-1370's text asks for the one call, and Hussain's word names the fold, not a refit.
- Chosen: G1, with G2 carried on the answer as stated limits (the detector's docstring and the
  provenance fields), never hidden.

## Gap

**Missing:** one call that returns the causal state, its fragility (exit probability, with the R-EST-16
haircut where ruled and the raw beside it) and the forward distribution, each with provenance, and
that degrades openly. **Today, in its absence:** a consumer must compose the estimator, the monitor and
a forecaster itself; the one that does (`cross_asset_loop`) records the parts, and any new consumer
would re-derive covariates, base rates and the haircut on its own, with no record of which component
version answered.

**What the mechanism does that no check requires:** it names every missing component with its reason
(a missing monitor is never read as "no exit"); it carries each component's model version; it reports
raw and acting fragility side by side so the ruling's effect is measurable; it accepts either estimator
(`FilteredLabelDetector`, `CrossAssetDetector`) or a caller-held state.

## Classification

Not money, a venue order, the universe or compliance; no §51 or §46.3 amendment; no append-only
rewrite; no external send. **No new number enters a decision path**: the predictor states no threshold
and sizes nothing; R-EST-16's 0.5 is the ruled figure, cited. Wiring it to a sizing consumer WOULD be a
capital decision and is not done: that waits on Hussain (R-RGM-1's unruled multipliers, R-CL04-1).

## Pre-mortem

Assume this failed in a month. (1) A consumer reads `fragility` as calibrated and cuts on a level: the
monitor is over-confident at the loud end; mitigated by carrying raw and haircut values and by no
threshold existing. (2) The re-point changed what the loop records: mitigated by the byte-identical
replay below. (3) A detector returns a state for a bar it has not labelled: `FilteredLabelDetector`
refuses unless the window's LAST bar carries a causal label. (4) The predictor is wired to sizing by a
later session without a ruling: its docstring and the absence of any size field say so.

## Research

Graded sources: `research/R-CL04-regime-sizing-multipliers.md` sections 7 and 16 (full text, graded).

| Grade | Source | Bears on |
|---|---|---|
| A | Gneiting & Raftery (2007), JASA, as cited in `regime_forecast` (climatology is the reference) | the forecaster slot's baseline |
| A | Cederburg, O'Doherty, Wang & Yan (2020), JFE 138(1) — argues against timed sizing | why the predictor is wired to no sizing |
| E | Shu, Yu & Mulvey (2024), arXiv:2406.09578 — label latency against noise | the detector's stated limits |

## Reconciliation

The code ran the three components apart and composed them in one script; the vault (R-EST-16,
2026-08-25) rules the haircut is applied where the probability is USED, not in the monitor — the
predictor applies it at its own output and keeps the raw; R-RGM-1 (2026-08-19) leaves the fragility
response unruled — the predictor states none. The research (CL-05's re-measure) found the ruled
forecaster loses to climatology: the predictor takes ANY of the three forecasters and leaves the
choice, an R-EST-16 question, to the caller. No disagreement is resolved by the build; each is carried.

## Measured on this tree

Derived from data, live store, 2026-12-10: `cross_asset_loop.fragility_fields` at HEAD (346439ae) and
re-pointed to the predictor, replayed over every recorded PANEL-I2 / CROSS-2 call (1,348 bars, models
fitted by the loop's own `fragility_models`): **1,348 of 1,348 identical**, 840 carrying fields.
Forward score of the recorded fragility since 2026-10-07: AUC 0.679 on 25 calls (95 % 0.39-0.95); the
monitor answered at BASE_RATE on all three dislocation days (R-CL04 section 15.1).

## Simulation

**Simulation leg (planted run):** tests/test_cl1370_regime_predictor.py

The predictor moves no figure in any decision path (it sizes nothing), so its own leg is the planted run. The sizing question beside it was simulated in the pre-registered gate below; that gate's `R24` names its seeds through a constant, so it is cited here, not declared as this note's leg.

R24 — the sizing simulation is `scripts/mc_cl1370_predictor_sizing.py` (pre-registration a1de7a71,
gate c2aa889c, record `artifacts/mc_cl1370_predictor_sizing/run_20261210.json`), plants RED (D-S with
fragility shuffled within state) and GREEN (A unmanaged; hindsight labels seen by the placebo), seeds
20261210 fixed and 20261211 fresh. Result (R-CL04 section 19, run f983b438): INCONCLUSIVE by the pre-registered rule
(the GREEN plant failed: hindsight tiers beat 72 % of placebos in the untouched universe). D-S, the
predictor's estimator + monitor fold, is the only scheme passing all four clauses in both deciding
worlds; the monitor-adds-value clause fails on the held book; since 2023-07-31 no scheme beats holding
less at a constant. The RED plant held. The scenarios the research covered (structural instability out
of sample, label latency, turnover at registry cost) are each reported in the record.

**Agreement:** the three legs agree that the PREDICTOR is right to build and wrong to wire.
The code says the parts work and were composed in one script; the store measurement says the re-point
changes nothing recorded (1,348 of 1,348); the simulation says the fold is the only candidate that
clears the clauses yet cannot be read as timing evidence (INCONCLUSIVE). They DISAGREE on one point:
the step-4 run puts D-S ahead of tiers on the untouched universe and behind them on the held book. That
disagreement is why sizing stays at A and the fold goes to the forward shadow, not to a consumer.

## The three ruled follow-ons, built (session A1, 2026-12-10, after the clear)

Handed by amos-assistant at Hussain's three rulings of 2026-12-10 (ledger addendum 1657 lists them).

### 1. `scripts/regime_loop.py` re-pointed to the predictor (RULED "yes")

**Gap.** The per-asset live loop still read `regime_estimator.filtered_labels` by hand, so the estate
had two regime calls: the predictor (cross-asset loop) and a hand-read labeller (per-asset loop).
**Build.** `label_call` asks `RegimePredictor(detector=FilteredLabelDetector())` at the window's last
bar. `Detection` gains `information_set` (the detector's own, "FILTERED"), so the row's field comes from
the predictor's answer rather than being restated. Three new recorded-only fields: `predictor`,
`regime_age_bars`, `predictor_missing`. No single-asset monitor or forecaster is fitted, so fragility is
ABSENT and the row names both as missing. Nothing reads the record into sizing. **What it does that the
check does not require:** one call path for both live loops, and every row now says which components
did not answer and why.

**Measured on this tree (derived from data, live log `data/loop_state/regime_loop_calls.jsonl`, 174,315
rows, and a snapshot of the live cache's daily files; `scripts/mc_cl1370_regime_loop_repoint.py`,
record `artifacts/mc_cl1370_regime_loop_repoint/result.json`):**
- A. Every FILTERED-2 first-poll row (window = seed through `seed_last_bar`): **1,290 of 1,290
  identical** HEAD vs predictor, and 1,290 of 1,290 equal to what the row recorded.
- B. Every FILTERED-2 kraken-live bar-roll row, on the vendor series through `as_of_bar`: **1,160 of
  1,160 identical**; 701 of 1,160 equal the record, informational only, because the live Kraken bar
  closes are not recorded and the vendor's close stands in for them.
- C. Every prefix of all 20 series over their last 400 bars: **8,000 of 8,000 identical**.
- The stated behaviour change (a last bar with no causal label writes no row) did not occur on any of
  the 10,450 windows.

### 2. The regime census (RULED: "retire any older regime forecasting files")

Run: `tools/capability_inventory.py --check` regime (165 modules), forecast (36), exit (280),
detector (62); Glob of `adaptive_apex/`, `scripts/`, `tests/` by name; every importer traced.
Canonical: `runtime/regime_estimator.py` (causal labeller), `runtime/regime_exit.py` (decay monitor),
`runtime/regime_forecast.py` (forecasters, detectors, `RegimePredictor`), `runtime/cross_asset_regime.py`
(the estimator `CrossAssetDetector` wraps).

| file | class | why / replacement and callers |
|---|---|---|
| runtime/regime_assess.py | DISTINCT | the §35 emitter seam (SVC-024); `PlaceholderEstimator` is a self-declared SEAM (S5), not a duplicate to route around. Callers: call_store, regime_events, regime_recorder, apex_harness_m11, family_regime_builders |
| runtime/regime_filter.py, runtime/regime_recorder.py (`FittedEstimator`), runtime/regime_parameters.py, research/regime_features.py, research/regime_fit.py, tests/synthetic_regime_harness.py | DISTINCT, PARALLEL MODEL — HELD for Hussain | the Gaussian-HMM path (R-EST-6/7/8, R-WIRE-1 stage one, "wired to RECORD, not to be consumed"). Same ROLE as `filtered_labels`, different model. Its only non-test consumer is the RG scenario family (`scenarios/family_regime_builders.py`, `apex_harness_m11.py`). Moving those onto the predictor changes what the RG scenarios score, which R3 forbids in a build. NOT deleted; the question is his (below) |
| runtime/regime_events.py | DISTINCT | EVT-013 change events; `_supporting` counts a run length as the detector's age does, a 4-line overlap, not a module |
| runtime/liquidity_regime.py | DISTINCT | spread state, not the market regime |
| runtime/cross_asset_panel.py, contracts/regime.py | DISTINCT | inputs and vocabulary the canonical modules read |
| research/regime_lag.py, regime_performance.py, regime_proposals.py, regime_weight_test.py, cross_asset_validation.py | DISTINCT | consumers and measurements of the labeller, not labellers |
| research/plot_regime.py | DISTINCT (dead) | plots the v1 strategy's `trend_up` gate; no caller, no test. Not an estimator component; retirement offered, not taken |
| alpha/ema_regime_v3.py, alpha/trend_breakout_v1.py | DISTINCT | strategy-local filters |
| alpha/empirical_bucket_forecast.py, run_regime_backtest.py | DISTINCT | not regime estimation |
| health/shadow_exit.py, tools/shadow_exit.py | DISTINCT | name match only (health shadow exit) |
| scenarios/family_regime.py, family_regime_builders.py | DISTINCT | the RG scenario set and its builders |
| testing/regime_sizing_shadow.py | DISTINCT | the CL-04 shadow record (item 3 below) |
| scripts/regime_estimator_accuracy.py, run_regime_proposals.py, build_cross_asset_panel.py | DISTINCT | runners of canonical code |
| scripts/mc_f11_regime_modules.py `_single_covariates` | FOLDED | library home now `regime_exit.single_asset_covariates`; the pinned gate keeps its copy, `tests/test_cl04_shadow_ds_bs.py` pins them equal |
| scripts/measure_cl719_stale_share.py `centred_labels` | DISTINCT | reproduces a recorded CL-719 measurement (centred hindsight truth) |
| scripts/loop_background.py `_forward_regime` | CALLER, not a module | reads `filtered_labels` by hand in the creation loop; recommended for the same re-point as item 1, with its own replay. Not taken here: a standing-loop change the ruling did not name |

**Finding (R3, where a build does not move the verdict).** No module is SUPERSEDED by the predictor:
the predictor's components had no older copies left once `cross_asset_loop` and `regime_loop` were
re-pointed. **Nothing was deleted, and no test was folded or retired: collected and passed are
unchanged by the census.** The one real duplication is the HMM path's parallel labeller, which has a
live consumer (the RG scenarios) that cannot be moved without changing what those scenarios score.
Question for Hussain: retire the HMM path (and re-point the RG scenarios, re-scored under §46.3), or
keep it as the ruled R-EST-6 model beside the causal labeller.

### 3. D-S and B-S in the shadow record (R-CL04-1 re-ask, RULED "yes")

**Gap.** The step-4 result asked for a forward test of D-S and B-S and nothing recorded one.
**Build.** `scripts/freeze_cl04_ds_bs.py` re-runs the gate's own world S on the held book and freezes,
into `artifacts/cl04_ds_bs_frozen/frozen_20261210.json`: B-S tiers (refused unless equal to the run
record's `worlds.S.tiers` to 3 dp: LOW_VOLATILITY_RANGE 1.0, VOLATILE_ADVANCE 0.551, VOLATILE_DRAWDOWN
0.468), D-S's per-state fit-window CDFs (11,664 and 11,219 points), and the decay monitor's parameter
set fitted through 2019-12-31, captured as `world_s` registers it. `regime_sizing_shadow.measure_ds_bs`
reads each live strategy's own series through `RegimePredictor(FilteredLabelDetector, frozen
ExitMonitor, haircut 1.0)`, decides on the previous bar, and writes `data/tester/
regime_sizing_shadow_ds_bs.jsonl`. It runs inside `measure`, so the tester cycle carries it with no
loop edit; a failure is recorded on the summary, never raised. **Nothing is wired to sizing.** Stated
difference from the gate: `rho_proxy` is cross-sectional and is computed over the record's live
strategies, not the gate's book. **What it does that the check does not require:** the record carries
the predictor's state, raw fragility and basis per row, so the re-ask can see WHY D-S released size,
not only that it did.

**Plants.** `tests/test_cl04_shadow_ds_bs.py` (11) and `tests/test_cl1370_regime_loop_repoint.py` (3):
14 of 14 RED on HEAD 615f153e, 14 of 14 GREEN with the build.
