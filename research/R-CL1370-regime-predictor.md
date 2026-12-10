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
