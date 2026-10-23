# REGIME-SIM — a per-strategy regime simulation: research, design, break-test

*Proposal, research only. Nothing is built. Session adaptive-apex-oneclick-prod-7a (named by
Hussain 2026-10-23, relayed by amos-assistant). Break-test run in a sealed copy: a git archive
of HEAD 371230b into the scratchpad, no .git, every GIT_* unset, four cache series copied in,
no live writes. Pre-registration hashed before each round (§5.1).*

**The question, in Hussain's words:** *"is there a way to run a simulation to see if once a
strategy gets the conditions it was designed to thrive in, how it would perform"*.

**The short answer.** Yes, and most of the parts already exist. The measurement that answers
the question honestly is narrower than "simulate markets": take the strategy's OWN net returns,
tag every bar with the regime the causal labeller declared at decision time, and resample the
bars of the regime the strategy was declared for, before anyone looked. The break-test found
that this works (power 0.855, false-positive rate 0.010, interval coverage 0.915). It also found
that the two more ambitious versions do not: generating synthetic prices and re-running the
strategy loses half to two thirds of a real edge, and a fitted HMM loses all of it. It also
found that **"good performance in its regime" is often the regime's own drift, not the
strategy**: on real XRP data a trend rule earned a net Sharpe of 1.52 in its declared regime
while simply holding XRP in the same bars earned 1.61.

---

## 1. What exists (inventory run first: `tools/capability_inventory.py --check regime`, 124 modules)

| Piece | Module | What it already does | What it does not do |
|---|---|---|---|
| Causal labeller | `adaptive_apex/runtime/regime_estimator.py` `filtered_labels` | FILTERED labels, threshold from the last `THRESHOLD_DEPTH_BARS` (1,008) bars strictly before each bar; `LABELLER_VERSION` FILTERED-2; three states only (R-VOC-4) | — |
| Hindsight target | same module, `smoothed_labels` | SMOOTHED labels for scoring | **Uses the same trailing 20-bar features; only the threshold is hindsight** (finding F-A, §5.3) |
| Per-regime split | `adaptive_apex/research/regime_performance.py` `breakdown` | mean, shape, `implied_trials`, `declared_in_real_time` required, thin slices labelled never merged | no uncertainty band, no null, no benchmark |
| Its caller | `adaptive_apex/research/measurement_runner.py` | refuses `regime_conditional` without the real-time declaration | — |
| Per-regime edge probability | `adaptive_apex/research/edge_map.py` | PSR per FILTERED cell; refuses `held_out` | absolute returns, no benchmark |
| Label lag | `adaptive_apex/research/regime_lag.py` | median lag, stale share (shadow bound 0.25, addendum 623) | — |
| Nested regime test | `adaptive_apex/research/regime_weight_test.py` | R-CL-09's position = signal x w(regime), default case only | challengers refused by ruling |
| Bootstrap | `adaptive_apex/research/hansen_spa.py` `_stationary_bootstrap_indices` | Politis-Romano, R-KILL-4's block 5.0 | — |
| Path risk | `adaptive_apex/research/monte_carlo.py` `path_risk` | drawdown distribution, block 17 | not regime-conditional |
| Power | `adaptive_apex/research/deflated_sharpe.py` `minimum_detectable_sharpe` | the smallest SR a span can certify | — |
| Pre-registration slot | Checklist item 20, w(regime) | label source, version, w per state, written before any test; a w tuned after results voids the row | no field for "the regime this strategy is FOR" |

**What is missing**, confirmed: nothing puts these together per strategy. In particular,
nothing:

- declares a strategy's designed-for regime before results exist;
- compares performance in that regime with a benchmark that removes the regime's own drift;
- puts an interval on that comparison; or
- simulates "a stretch of its conditions" from the strategy's own record.

amos-assistant's reading was "a simulator that generates many synthetic market paths". The
break-test shows that version is the wrong core (§5.4).

## 2. What governs, cited not re-derived

- **R-VOC-4:** the single-asset states are LOW_VOLATILITY_RANGE, VOLATILE_DRAWDOWN and VOLATILE_ADVANCE. A strategy cannot be declared for a cross-asset regime (risk-on) until a cross-asset model exists.
- **R-EST-5 and F60:** the labeller's depth is 1,008 bars, with a floor of 250.
- **R-EST-3, R-EST-10:** state count by diagnostic; MIN_DIAGONAL 0.80.
- **R-EST-8, R-EST-9:** Apex owns the filter; statsmodels is a test-side oracle only.
- **§35, `information_set`:** a SMOOTHED label never reaches a decision path.
- **R-KILL-4:** stationary bootstrap, block 5.0, 10,000 resamples, seed 20260821, alpha 0.05. *(The break-test used 1,000 resamples for speed; a build uses the ruled 10,000.)*
- **R-CL-09:** the regime arms are ONE nested test and one trial; Phase 4 authorises the default case only.
- **R-CL-17:** the regime map is fitted in-sample only. `edge_map` refuses `held_out` by name.
- **R-CL-15:** the regime-lag door. Its stale-share bound of 0.25 is in shadow (addendum 623).
- **R-CL-23:** the creation score is the DSR on held-out, deflated by the registry's clustered count.
- **Checklist item 20:** w(regime) is written before any test, on filtered labels only.
- **Costs:** `execution/cost_registry.py`, no default and no silent zero.

## 3. Research: how this is done properly

1. **Regime-switching models.** Hamilton (1989, *Econometrica*) is the regime-switching model the estate's HMM line descends from. Simulating from a fitted model generates only the structure the model contains. A Gaussian-emission HMM has no dependence *within* a state, so any edge living in within-regime dependence (momentum, mean reversion) is absent from its paths. López de Prado (2019, *Tactical Investment Algorithms*, SSRN 3459866) argues for exactly the question asked: test a "tactical" strategy on synthetic data from the regime it targets, rather than assume it is all-weather. He is explicit that this needs a credible model of the data-generating process. That condition is the crux, and §5.4 measures what happens when it is not met.
2. **Resampling within regimes.** The stationary bootstrap (Politis & Romano 1994, *JASA*) keeps short-range dependence. Block length by Politis & White (2004), corrected by Patton, Politis & White (2009, *Econometric Reviews* 28(4):372-375). The matched-block bootstrap (Carlstein et al. 1998, *Bernoulli* 4(3)) joins blocks by state to reduce seam damage. Bootstrap work on Markov-switching models (arXiv 2106.05092) separates two approaches: a parametric one (simulate the chain from the estimated transitions) and a nonparametric one (redraw regimes from smoothed probabilities). It warns that the second may understate regime uncertainty. *(Grade: abstract and secondary reading for the last two, not full text.)*
3. **Conditional performance evaluation.** Ferson & Schadt (1996, *J. Finance* 51(2):425-461) is the origin. Performance must be judged against a benchmark conditioned on the same public information, or conditional exposure to the market is credited as skill. Here that means: compare the strategy in a regime with holding the instrument at the same exposure in the same regime. Otherwise the regime's drift is reported as the strategy's edge.
4. **Multiplicity.** Splitting by regime is multiple testing, as `regime_performance` already says (White 2000; Hansen 2005). A single regime declared in advance is one hypothesis. Choosing the best of three afterwards is three.
5. **Power.** Bailey & López de Prado (2012) PSR and MinTRL, inverted in the estate as `minimum_detectable_sharpe`. A regime that occupies 11-16% of bars (§5.6) gets about an eighth of the sample.

## 4. The design (what would be built)

**4.1 Declaration (pre-registered).** A new field, `target_regimes`, on the §E form beside item
20. It holds a non-empty subset of the three R-VOC-4 states, plus a one-line basis from the
strategy's own hypothesis (R1: cited or a priori). It is recorded at spawn and frozen on the
record like `regime_weight_values`. A strategy without it reads **NOT DECLARED**: never
inferred, and never filled from results. It must be separate from item 20 because nearly every
spawn carries `w_form="flat"`, which names no target.

**4.2 Tagging.** The strategy's net per-bar return is net of registry cost, priced by date
through `research/backtest_costs.price_window` with `known_by`. Each bar is tagged with the
FILTERED label declared at the decision bar (the close before the move), FILTERED-2, and the
labeller version is recorded. Bars before the labeller's warm-up are untagged and excluded,
never assigned.

**4.3 Three numbers per strategy, in this order.**

- **(a) How it performs in its regime.** Absolute: net annualised Sharpe and return on target bars, with a stationary-bootstrap 90% interval. This answers the question literally.
- **(b) Whether that is the strategy or the regime.** Exposure-matched excess `x_t = net_t - pbar_R r_t`, where pbar_R is the strategy's mean exposure in that regime. The **EDGE test** is a one-sided stationary bootstrap of mean x on target bars at R-KILL-4's parameters, AND the observed excess SR must be at least `minimum_detectable_sharpe` at the target bar count (PSR-consistent). It is one pre-registered comparison.
- **(c) Whether it is specific to that regime.** The difference in **volatility-normalised** excess (x divided by the trailing 20-bar sd known at decision time) between target and other bars, against a circular-shift null of the label sequence. It is reported with its measured power and is not required.

**4.4 The simulation itself: "a year in its conditions".** Stationary-bootstrap the
strategy's own target-bar net returns into 252-bar (or 365-bar) paths, 10,000 of them. Report
the distribution of the annual log return, the share of negative years, and the p95 drawdown.
Beside it go the realistic version (occupancy and mean spell length of the target regime from
the labeller's own record) and, from (b), the share of the result that is the regime's drift.
**No prices are generated and the strategy is not re-run** (§5.4).

**4.5 Verdict vocabulary.**

- THIN: fewer than 30 target bars (`MIN_SLICE_ROWS`).
- EDGE IN ITS REGIME, REGIME-SPECIFIC: (b) and (c) both pass.
- EDGE IN ITS REGIME, NOT SHOWN SPECIFIC: (b) passes, (c) does not.
- NOT DETECTED: (b) fails. It carries the MDS, so it says how large an edge could have been seen.

A hindsight-labelled table is never a verdict input: only FILTERED labels enter, and the
real-time guarantee is that structure (§5.3).

**4.6 Where it sits.** Shadow and informative. It is recorded on the judged row and printed
nightly, and gates nothing; making it a door is a §51 amendment. Windows: in-sample and forward.
**Never held-out** (R-CL-17, `edge_map`'s refusal), so it spends none of the judge's one look.
It selects nothing, so it consumes no KC4 trial. The other two regimes are shown descriptively
without p-values, so the table cannot become a best-of-three menu.

## 5. Break-test (sealed copy, two pre-registered rounds)

### 5.1 Method

Planted worlds: a three-state hidden Markov chain (calm, volatile-down, volatile-up). The
diagonals are 0.985 and 0.97, and the drifts and vols are stated in the harness. There are
2,800 daily bars and 200 seeds per world. The strategy is long-only one-bar momentum, at
SPY.US registry cost (4.1 bps a side, resolved 2026-10-22 inside the copy). The worlds:

- **W1 (true regime edge):** AR(1) 0.15 in the volatile states only.
- **W0 (null twin):** no dependence anywhere.
- **W6 (uniform edge):** AR(1) 0.15 in every state.
- **W2 (hindsight-only edge):** dependence 0.35 only in the first 8 bars of each volatile spell.
- **W3 (thin):** 700 bars.
- **W5 (simulator comparison):** generation and re-run, compared below.

The declared target throughout is {VOLATILE_DRAWDOWN, VOLATILE_ADVANCE}.

Pre-registration file `PREREG.md`: round 1 sha256 `2caed9a5…cc9b`, round 2 sha256
`5d64e110…fbfe`. Round 2 was written after round 1 was graded and run on FRESH seeds 201-400.
The planted truth for W1 is the target excess mean over a 200,000-bar run: 0.001063 a bar.

### 5.2 Round 1, as pre-registered

| Criterion | Result | Pass |
|---|---|---|
| P1 W1 CONFIRMED >= 0.80 | 0.740 (edge alone 0.855) | **FAIL** |
| P2 W0 false edge <= 0.081 | 0.025 (best-of-3 unregistered 0.055; absolute-SR 0.030) | PASS |
| P3 W6 not read as specific | CONFIRMED 103 > NOT_SPECIFIC 76 | **FAIL** |
| P4 W2 CONFIRMED <= 0.10, HINDSIGHT_ONLY modal | 0.090; UNDERPOWERED modal | **FAIL** |
| P5 W3 THIN labelled; none CONFIRMED below MDS | THIN all labelled; 3 CONFIRMED below MDS | **FAIL** |
| P6 HMM <= 25%, bootstrap re-run >= 60% | -19%; 35% | split |
| P7 90% CI coverage in [0.85, 0.95] | 0.900 | PASS |
| Cost at BTC registry 80 bps/side on W1 | NO EDGE on all 200 | correct, net reading |

### 5.3 What each failure found, and the redesign (round 2, fresh seeds)

- **F-A: the estate's SMOOTHED labels are not hindsight.** They use the same trailing 20-bar features as FILTERED, with only the threshold taken from the full sample. Stale share between them was about 0.03, and their edge rate on W2 (0.090) was *below* FILTERED's (0.115), against an oracle rate of 0.370. A centred-window labeller was tried in round 2 and did no better (0.060 against the oracle's 0.315). **Conclusion: no price-feature hindsight comparator reliably exposes an onset edge, so detectability cannot rest on a comparator.** It rests on structure: only FILTERED labels enter the verdict. Under that rule W2 confirms at 0.035, about alpha, so a hindsight-only edge is not passed. The HINDSIGHT_ONLY flag is dropped from the verdict set as unreliable. Separately, `measure_lag` scores FILTERED against this SMOOTHED target, so the lag door's 0.03-level stale shares measure threshold drift, not detection delay. Logged as leftover F-A in §7.
- **F-B: raw excess makes a uniform edge look regime-specific.** Excess per bar scales with volatility. Normalising by the trailing sd known at decision time fixed it: W6 CONFIRMED 0.065, NOT_SPECIFIC modal (170 of 200).
- **F-C: specificity is expensive to prove.** On normalised excess, W1 CONFIRMED is 0.545. Edge-in-target holds 0.855, but its specificity is shown only 0.58 of the time at about 11 years of daily data. **Not re-tuned.** The design therefore reports specificity with its power and does not require it.
- **F-D: a bootstrap p can pass where PSR says the span cannot certify.** Requiring SR >= MDS as well cost nothing on W1 (0.855 either way) and removes the three cases.
- **F-E: UNDERPOWERED versus NO_EDGE carried no information.** A null almost always sits below the MDS (170 of 200). The two were merged into NOT DETECTED, which carries the MDS.

| Round 2 | Result | Pass |
|---|---|---|
| R2a W6 CONFIRMED <= 0.081, NOT_SPECIFIC modal | 0.065; modal | PASS |
| R2a W1 CONFIRMED >= 0.80 | 0.545 | **FAIL, finding F-C** |
| R2b edge rule power cost | none (0.855 / 0.855); W3 none below MDS | PASS |
| R2c centred hindsight >= 0.8 x oracle | 0.060 against 0.315 | **FAIL, finding F-A** |
| R2c W0 HINDSIGHT_ONLY <= 0.081 | 0.005 | PASS |
| W0 false edge, fresh seeds | 0.010 | PASS |
| W1 90% coverage, fresh seeds | 0.915 | PASS |
| W2 CONFIRMED (hindsight-only edge passed as real-time) | 0.035 | caught |

### 5.4 Simulating markets versus resampling the strategy (W5, R2e)

| Method | Share of the planted W1 edge recovered (200 seeds; s.e. about 0.03) |
|---|---|
| Fitted Gaussian HMM paths, true parameters (the best case for any fit) | **-0.19**: the edge is gone, and costs remain |
| Regime-switching block bootstrap of raw bars, labeller and strategy re-run, block 5 | 0.33 |
| same, block 17 | 0.50 |
| same, block 50 | 0.53 |
| Stationary bootstrap of the strategy's own tagged returns (the design, §4.4) | **1.03** (preserved by construction) |

Generating markets and re-running the strategy breaks the very dependence the strategy trades,
at every seam. It also re-labels the synthetic path differently from how it was generated. No
block length tried reaches the pre-registered 60%. **Path generation is therefore not an edge
measurement in this estate.** It stays useful only for path questions (drawdown shape, regime
occupancy stress), and then with the attenuation stated.

### 5.5 What passed, in one line

The design (§4) holds:

- Edge-in-target: power 0.855, false-positive rate 0.010.
- Interval coverage: 0.915.
- Thin regimes: labelled.
- A uniform edge: not called specific.
- A hindsight-only edge: not passed.
- Costs: at registry, net.

It also states one weakness openly: specificity is underpowered at about 11 years of daily
data.

### 5.6 Real-data illustration (pre-registered rules and targets; NOT a verdict on any estate strategy)

The two rules, with their targets declared before any run:

- **Trend (T):** long when EMA20 > EMA100. Target {VOLATILE_ADVANCE}.
- **Dip (M):** long for one bar after a close below the 5-bar low. Target {LOW_VOLATILITY_RANGE}.

Costs are at registry, using the 2026-10-22 schedule over all history. A build prices by date.

| Series | Rule | Verdict | Net ann. SR in target | Hold ann. SR, same bars | Target occupancy, mean spell | "Year in its regime": median log return [p05, p95] |
|---|---|---|---|---|---|---|
| BTC-USD (80 bps) | T | EDGE, NOT SHOWN SPECIFIC (p 0.003; spec. p 0.24) | 1.16 | 0.67 | 10.8%, 6.3 bars | +0.91 [-0.74, +2.57] |
| BTC-USD | M | NOT DETECTED | -2.13 | 1.02 | 77.4%, 54.9 bars | -0.49 [-0.95, -0.14] |
| XRP-USD (80 bps) | T | **NOT DETECTED (p 0.25)** | **1.52** | **1.61** | 15.1%, 9.7 bars | +1.86 [-0.94, +4.98] |
| XRP-USD | M | NOT DETECTED | -2.50 | 0.05 | 73.7%, 57.8 bars | -0.66 [-1.21, -0.20] |
| SPY.US (4.1 bps) | T | NOT DETECTED | 0.61 | 0.63 | 15.9%, 6.5 bars | +0.08 [-0.11, +0.27] |
| SPY.US | M | NOT DETECTED | 0.43 | 0.75 | 66.3%, 51.9 bars | +0.03 [-0.08, +0.13] |
| ETH-USD | both | **COST ABSENT**: no registry schedule; not run (no silent zero) | | | | |

Three things this shows:

1. **The drift trap is real on our own data.** XRP's trend rule earns a net Sharpe of 1.52 inside its declared regime, and a simulated "year in its conditions" has a median of +186% (log). The same bars held passively earned 1.61. The excess test reads NOT DETECTED, correctly. A simulation of absolute performance alone would have reported a strong strategy.
2. **The designed-for regimes are short.** On daily bars the volatile states last 6-10 bars on average and occupy 11-16% of the time. "A year in its conditions" is a counterfactual that does not happen. It is reported beside occupancy and spell length, never alone.
3. **The procedure separates "edge exists here" from "edge is specific to here"** (BTC trend).

## 6. Remaining gaps, stated

1. **Specificity power (F-C).** Showing an edge is specific to its regime needs much more data than showing it exists. At about 11 years of daily data, 0.58 of true cases are confirmed. Not tunable without changing the check.
2. **No reliable hindsight comparator (F-A).** Detectability is guaranteed by construction (FILTERED only), not by measuring a hindsight gap.
3. **Three states only (R-VOC-4).** A strategy designed for a cross-asset or liquidity regime cannot be declared until a model that reads those inputs exists. The cross-asset loop (CROSS-2, `PANEL-I2`) is a separate model.
4. **One instrument and one bar size per run.** Intraday regimes were not tested. The labeller's lookback and depth are in bars, so they transfer by R-EST-5; the volatility normaliser's 20 bars was chosen a priori.
5. **The illustration's costs use one dated schedule over all history.** A build prices by date with `known_by`. ETH-USD has no schedule.
6. **Block 5.0 is R-KILL-4's figure for a mean.** That is what (b) tests. The year-path drawdown in §4.4 would read more correctly at `monte_carlo.DEFAULT_BLOCK` 17. Choosing between them is part of RS-3.
7. **The planted worlds are one family** (a Markov chain with AR within states). A real edge from, say, a calendar or cross-sectional mechanism was not planted.

## 7. LEFTOVERS

- *(FAULT, not logged by this research session; for amos-assistant to route through the door)* **F-A:** `smoothed_labels` shares FILTERED's trailing features, so it is not a hindsight target. `regime_lag.measure_lag` scored against it measures threshold drift, not detection delay (stale share about 0.03 on every planted world, against an oracle onset lag the filter visibly carries). This bears on R-CL-15's lag door and the 0.25 shadow bound. The file and the quote: `adaptive_apex/runtime/regime_estimator.py` `smoothed_labels` computes `feats = {i: features_at(closes, i) ...}`, and `features_at` *"Reads only bars at or before `index`"*, so the only hindsight is `threshold = _quantile(vols, vol_quantile)` over the whole series. R4 routing: steps 2 and 3 (the docstring calls it *"Hindsight labels"*, which is true of the threshold only), so it is a contradiction between the docstring's claim and its body. Evidence: harness `round1_results.txt`, the "stale share median" lines.
- *(FINDING, no fault)* **ETH-USD has no cost schedule** but has a cached daily series; any regime study of it reads COST ABSENT. That is correct behaviour.

## 8. Sources

- Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica* 57(2).
- Politis, D. N. & Romano, J. P. (1994). The stationary bootstrap. *JASA* 89(428).
- Politis, D. N. & White, H. (2004). Automatic block-length selection for the dependent bootstrap. *Econometric Reviews* 23. Correction: Patton, Politis & White (2009), *Econometric Reviews* 28(4):372-375, https://public.econ.duke.edu/~ap172/Patton_Politis_White_2009.pdf
- Carlstein, E. et al. (1998). Matched-block bootstrap for dependent data. *Bernoulli* 4(3), https://projecteuclid.org/journals/bernoulli/volume-4/issue-3/Matched-block-bootstrap-for-dependent-data/bj/1174324983.full
- Bootstrap for Markov-switching state-space models, arXiv 2106.05092, https://arxiv.org/pdf/2106.05092
- López de Prado, M. (2019). Tactical Investment Algorithms. SSRN 3459866, https://papers.ssrn.com/abstract=3459866
- Ferson, W. & Schadt, R. (1996). Measuring fund strategy and performance in changing economic conditions. *J. Finance* 51(2):425-461, https://ideas.repec.org/a/bla/jfinan/v51y1996i2p425-61.html
- White, H. (2000). A reality check for data snooping. *Econometrica*. Hansen, P. R. (2005). A test for superior predictive ability. *JBES*. Bailey, D. & López de Prado, M. (2012). The Sharpe ratio efficient frontier. *J. Risk*. (Already the estate's cited sources, via `hansen_spa` and `deflated_sharpe`.)

## 9. Evidence

The sealed-copy harness, PREREG.md, and round 1, round 2 and real-data outputs are kept in
this session's scratchpad (`harness/`). The scratchpad is not in the repo. The harness's design
is fully specified in §4-§5, so a build re-derives it under its own gate.
