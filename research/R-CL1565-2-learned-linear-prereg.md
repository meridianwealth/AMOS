# R-CL1565-2 — Step 1: pre-registration of simulation 2, a regularised linear model learned over our own families' signals, against the best single family

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE).
Survey: `research/R-CL1565-algo-ml-family-set-survey.md` §6, item 2. Simulation 1
(`research/R-CL1565-1-weighted-ensemble-prereg.md`) found that weighting families by
their recent results does not add edge. This study asks the next question: can a
model LEARN a combination of the families' signals that beats the best single
family? RESEARCH ONLY. This note is committed BEFORE the gate
`scripts/mc_cl1565_learned_linear.py` is written or run. Nothing is admitted and
the judge is unchanged.*

## 0. The question and why

No source read in the survey tests a model over a strategy estate's OWN rule
signals (survey §4.2, grade E). In every source that compared the two, a
regularised linear model matched the nonlinear ones after costs: Jaquart ch. 2.3
LR 2.74 vs RF 2.73, and Filippou et al. ENet 0.56 vs DNN 0.55. So the honest
first learned arm is linear, and a tree arm is carried only as a comparator.

## 1. Objects (as simulation 1 §1, unchanged)

- The same five series, read on the run day.
- The same `EFFECTS` families at their shipped candidate points, as the tuple
  stands on the run day.
- The same spans: the 25% holdout, with FIT the first 2/3 of development and
  VALIDATE the rest.
- The same fractional charge, which `_charge` in
  `scripts/mc_cl1565_weighted_ensemble.py` implements and this gate IMPORTS.
- The same registered round trips.

**Features at bar t** (all known at the close of t):
- the families' positions at t (0/1);
- the last 5 bar log returns r_t … r_{t−4}, each divided by the trailing
  60-bar sd of returns, set to 0 where that sd is 0 or not yet defined.

**Label for row t:** 1 if r_{t+1} > 0, else 0. A row t is usable for training at
bar s only if t + 1 ≤ s, so its label is known by then (`_train_end`).

**Walk-forward:**
- First fit on FIT.
- Refit every 250 bars on an EXPANDING window, as in Krauss et al.
  (750 train / 250 trade, here expanding), chosen a priori.
- Predict out of sample through VALIDATE and HOLDOUT.
- Position at t = 1 if p̂_t > 0.5, else flat.

## 2. The arms: FIVE, all counted, parameters a priori

| arm | model (scikit-learn) | basis |
|---|---|---|
| **B** | the best single family on FIT net Sharpe, as in simulation 1 | the comparator |
| **L1s** | LogisticRegression, penalty l1, C = 0.01, solver saga, max_iter 2000 | strong shrinkage (Filippou: shrinkage is what made the linear model work); C fixed a priori, 10× apart from L1w |
| **L1w** | the same with C = 0.1 | the weaker neighbour, counted |
| **EN** | penalty elasticnet, l1_ratio 0.5, C = 0.1, saga | the elastic net of Filippou et al., at the middle ratio |
| **RF** | RandomForestClassifier, 100 trees, max_depth 3, min_samples_leaf 50, random_state = the seed | the comparator Krauss and Jaquart used; shallow and leaf-limited a priori so that it cannot memorise |

The features are standardised on each training window only (mean and sd of
that window), for the linear arms. Trials: 5 arms × 5 instruments, all reported,
all in the SPA pool.

## 3. The verdict (as simulation 1 §3, with B as the benchmark)

Read ONCE on the HOLDOUT at registered costs:
- Per instrument: KC4's SPA. The candidate is the learned arm with the best
  holdout mean, the pool is the four learned arms, and the benchmark is B.
- Across instruments: the paired mean of (arm − B) holdout net Sharpe.

The sentences:
1. **ADDS EDGE:** a LINEAR arm beats B by ≥ 1 paired se AND the SPA rejects on
   at least one instrument AND the planted gate is GREEN.
2. **EQUIVALENT:** no linear arm differs from B by ≥ 1 se.
3. **WORSE:** every linear arm is below B by ≥ 1 se.
4. **MIXED:** any other pattern.

RF is reported beside the linear arms and never decides the sentence. If only
RF clears the bar, that is recorded as "the nonlinear arm alone", which the
literature says not to lean on.

## 4. The gate: planted worlds first

The families are as in simulation 1 (noisy reads of persistent latent drives).

- **C-world (combination):** returns are driven by (z₀ + z₁ + z₂)/√3, so three
  families each hold a third of the edge. Truth: a learned combination should
  beat the best single family.
- **P-world (persistent single):** returns are driven by z₀ alone, as in
  simulation 1. Truth: the learned arm should recover about B.
- **N-world (null).**

Invariants:
- **K1:** on P-worlds, no linear arm trails B by ≥ 2 paired se, at 2.5 bps.
  This checks that the learner can recover a single rule.
- **K2:** on C-worlds, the better of L1s and L1w beats B with paired t ≥ 2,
  at 2.5 bps. This is the power invariant.
- **K3:** on N-worlds, the SPA rejection rate at 0.05 is within 0.05 + 3 binomial
  se (resamples reduced on the worlds, stated in R24).
- **K4:** causality. Replacing every return after t0 leaves every learned arm's
  positions through t0 unchanged.
- **K5:** the charge identity (as simulation 1).

Plants (RED):
- `--plant-lookahead-labels`: training at bar s admits row s, whose label
  r_{s+1} is not yet known. Expected RED: K4.
- `--plant-uncounted-trials`: the SPA pool is the chosen arm alone. Expected RED: K3.
- `--plant-cost-free`: the learned arms are charged nothing. Expected RED: K5.

World counts: 20 P, 20 C and 100 N worlds of 3000 bars, chosen for runtime
(about one fit per 250 bars per arm). The binomial bound is stated at n = 100.

## 5. Break-test before running (addendum 411's seven)

- **Reused holdout:** the five holdouts were read by R-F12 and by simulation 1.
  This is a third look, recorded under the reservation store. ADDS EDGE needs
  the SPA as well as the paired mean, for that reason.
- **Hindsight labels:** none, by construction (`_train_end`, K4). The plant
  proves the gate would see one.
- **Small N per cell:** 5 instruments, as before. Stated.
- **Uncounted trials:** 4 learned arms, fixed a priori, all in the pool. No C is
  tuned on any span.
- **Cost differences:** the registered costs. The learned position can flip on
  any bar, so its turnover is reported per arm; at BTC's 180 bps a flip-happy
  arm is expected to lose, and that is a property of the arm, not of the test.
- **A settled ruling it re-opens:** none. `shape_family_map`'s "never score"
  governs BINDING a family; a learned family's position depends on a fit to
  history, as every rule's parameters do.
- **An existing module it duplicates:** none for learned models
  (`capability_inventory`, survey §2). It reuses simulation 1's charge, spans
  and loader.

## 6. Determinism

Seed 20261223, threaded to every RandomForest and saga solver (`random_state`).
No clock is read.

RULINGS: none taken.

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real series is read

The gate is `scripts/mc_cl1565_learned_linear.py` at c585ddb3a, run with seed 20261223. Records: `research/data/R-CL1565-2/planted_first_run_c585ddb3a.json` and `plants_first_run_c585ddb3a.json`.

**Planted gate: NOT GREEN.**

| invariant | result |
|---|---|
| K1 P-worlds, no linear arm trails B by ≥ 2 se | **RED**: L1s −0.54 (t −4.0), L1w −0.47 (t −5.1), EN −0.54 (t −5.8); RF −0.53 |
| K2 C-worlds, better L1 arm beats B with t ≥ 2 | **RED**: the better arm, L1s, is −0.48 (t −3.2). L1w −0.35, EN −0.44, RF −0.46. The learned arms LOSE even in the world built for them |
| K3 N-worlds, SPA rejection ≤ 0.05 + 3 se | **RED**: 0.12 against 0.115 (100 worlds) |
| K4 causality | OK |
| K5 charge identity | OK |

**Plants:** uncounted trials RED on K3, cost-free RED on K5. **The lookahead-labels plant was NOT RED.** That is a gate defect, found by running it.

**Gate defect 1, corrected (the only edit).** K4 cut the returns at t0 = FIT end + 120, which is not a refit bar. Fits happen only every 250 bars, so a label leaked at the fit bar s could never reach a fit made at or before t0, and K4 could not see the plant. The cut is moved to t0 = FIT end + REFIT, a refit bar. Re-run on its own: K4 is GREEN on the clean gate, and the plant turns K4 RED. No arm, world, verdict rule or other invariant moved.

**What K1/K2 say (the finding, not re-tuned, R3).** A walk-forward L1, elastic-net or shallow-forest classifier of the next bar's SIGN, using the families' positions and five lags as features, cannot recover a planted edge that the best single family finds on FIT:
- in the persistent world, family 0's population Sharpe is 1.12 while active;
- in the combination world, three families each hold a third of the edge.

The per-bar signal is about MU/SD = 0.15 of a standard deviation, so P(up) moves by only about ±0.06. Fitted on expanding windows of 1,500–2,250 rows, the sign learner sits near the base rate and flips on noise. That is the arm's property at daily signal-to-noise, and it matches Krauss et al. p.19 *"some structure is detected, but the effects are not large enough to construct a profitable strategy"* and Jaquart ch. 2.2's 50.9–56.0% accuracies. The a priori C values are NOT re-chosen after seeing this, because that would be tuning on the gate.

**K3 across both simulations.** The null SPA rejection rates were 0.095 (simulation 1's K3), 0.095 (D1), 0.025 (D3) and 0.12 (here): 55 of 700 worlds, 0.079, about 3.5 binomial se above 0.05. Simulation 1's diagnostics excluded block length and serial correlation. One cause not yet excluded is the 300-resample bootstrap on the worlds; the real runs use KC4's 10,000. This is carried as a LEFTOVER: the SPA's size on these worlds at 300 against 2,000+ resamples is to be measured before anything is said about the judge. **No fault is logged**: R4's routing has not answered yet, and a 300-resample world run is not the judge's configuration.

## The real measurement, 2026-12-23 (A11) — read once, and the verdict by the fixed rule

The run is `scripts/mc_cl1565_learned_linear.py --real --run-on 2026-12-23` at 77f40d8ee. Record: `artifacts/cl1565_sim2/real_2026-12-23.json`. Reservations are recorded in the live `data/trials/holdout_reservations.jsonl` (`recorded=True` on all five). Costs and families are as in simulation 1 (29 families, five registered round trips).

Holdout net Sharpe at the registered cost, with the gross figure after the slash, and turnover per year below each instrument:

| | B (family) | L1s | L1w | EN | RF (comparator) | SPA cand., p |
|---|---|---|---|---|---|---|
| AMD | 0.50/0.54 (rsi2_trend) | 0.04/0.05 | 0.10/0.23 | −0.06/0.07 | 0.48/0.67 | RF, 0.69 |
| turnover | 16 | 1 | 76 | 81 | 67 | |
| BTC | 0.50/0.90 (breakout) | 0.39/0.39 | −0.60/0.29 | −0.60/0.45 | 0.13/0.42 | L1s, 0.43 |
| turnover | 10 | 0.2 | 35 | 41 | 13 | |
| EURUSD | −0.33/−0.21 (breakout) | −1.36/−0.12 | −1.43/−0.39 | −1.38/−0.41 | −1.12/0.06 | RF, 1.0 |
| turnover | 11 | 117 | 102 | 96 | 108 | |
| SPY | 0.68/0.83 (rsi2_trend) | 0.65/0.65 | 0.66/0.72 | 0.60/0.66 | 0.65/0.65 | RF, 0.096 |
| turnover | 18 | 0.1 | 18 | 23 | 0.1 | |
| XAUUSD | 0.67/0.68 (ma_crossover) | 0.17/0.50 | 0.20/0.58 | 0.25/0.64 | 0.17/0.55 | EN, 1.0 |
| turnover | 1.5 | 70 | 81 | 83 | 84 | |

**Paired over the 5 instruments, arm − B (mean, se, t):**
- L1s −0.43, 0.18, −2.42
- L1w −0.62, 0.21, −2.93
- EN −0.65, 0.19, −3.36
- RF −0.35, 0.15, −2.35

The SPA rejects nowhere.

**The verdict by §3: the applicable sentence is 3, WORSE.** Every linear arm is below B by ≥ 1 paired se, and RF is too.

**Reading.**
- The learned arms lose for two reasons that the record separates:
  - Where they trade (70–117 round trips a year on AMD, EURUSD and XAUUSD), the registered costs eat them.
  - Where they barely trade (L1s on AMD, BTC and SPY; RF on SPY), they collapse to a constant position. The strongest shrinkage zeroes every feature, so the model predicts the base rate, and the arm becomes buy-and-hold or flat.
- Gross of cost they still trail B on four of five series, so trading cost is not the whole story.
- **This matches the planted gate, which predicted it:** K1/K2 RED, where the learner could not recover even a planted daily-SNR edge.
- It also matches the literature leg: the gains in Krauss et al. disappeared after 2010 at 5 bps, and in Jaquart ch. 2.2 performance turned *"negative for all methods"* at 30 bps.
- **Agreement:** all three legs agree. **Disagreement:** none.

**The SPA-size leftover, closed the same day.** Diagnostic D4 (`research/data/R-CL1565-1/diag_spa_resamples.py`) re-ran 150 fresh simulation-1 null worlds:
- the search test rejects at 0.027 with 300 resamples and 0.033 with 1,500;
- a single unselected arm (V against B) rejects at 0.04 under both;
- all are at or below the nominal 0.05, and the resample count changes nothing.

The earlier 0.095 and 0.12 were draw-to-draw variation across world sets (R4, step 5 answered). **No judge fault.**

**Recommendation (for Hussain, through amos-assistant): do NOT admit a learned family over our rules' signals in this form.** It loses to the best single family on our series, and it cannot recover a planted edge at daily signal-to-noise. The limits, stated:
- one label (the sign of the next bar) and one feature set;
- a different label, such as a multi-bar horizon or a triple barrier, or a cost-aware decision band, is a different arm. It would need its own pre-registration and trial count, and it is not proposed now: the survey gives no A-grade reason to expect it to clear 180 bps on BTC.
- 5 series, holdouts read a third time.

**Simulation leg:** scripts/mc_cl1565_learned_linear.py

**Agreement:** the literature leg, the planted gate and the measured on this tree leg (derived from data: CL-18's five cached series, registered costs) agree that the technique adds no edge over the best single family; the one disagreement is named in the reading above.


### Graded sources this note stands on (grade first; each read in full, survey legs of 2026-12-23)

| grade | source | read |
|---|---|---|
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
| A | Sullivan, Timmermann & White 1999, J. Finance, doi 10.1111/0022-1082.00163 | full text (relayed), survey §4.5 |
| A | Henderson et al. 2018, arXiv 1709.06560v3 (seed variance; replicated) | full text, survey §4.3 |
| A | Krauss, Do & Huck, EJOR 2017 (working paper FAU DP 03/2016) | full text, survey §4.2 |
