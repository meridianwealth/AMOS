# R-CL1565-1 — Step 1: pre-registration of simulation 1, a performance-weighted ensemble across the hunted families against the best single family and the equal-weight vote

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE).
Survey: `research/R-CL1565-algo-ml-family-set-survey.md` (126fdde87), §6 item 1.
RESEARCH ONLY. This note is committed BEFORE the gate
`scripts/mc_cl1565_weighted_ensemble.py` is written or run, and before any real
series is read for this question. Nothing here admits a family, edits
`config/theme_variants.yaml`, or changes the judge; any recommendation goes to
Hussain through amos-assistant as a dated-admission ask with its evidence.*

## 0. The question

Does a performance-weighted ensemble of the hunted families' signals on one
instrument capture edge that the best single family, chosen on development,
does not — net of the registry's costs, out of sample, with every arm counted
as a trial? And if it does not, is it EQUIVALENT to the best single family?
Bajgrowicz & Scaillet 2012 §2.3 predicts *"Setting more weight on the better
rules has an effect very similar to reducing the FDR target level to keep fewer
rules"*. If that holds, weighting is the judge's own selection re-expressed and
is not new search space.

## 1. Objects (fixed now)

- **Cells:** CL-18's five series (`scripts/mc_fit_arms.CL18_STEMS`: AMD, BTC,
  EURUSD, SPY, XAUUSD), read from the cache as it stands on the run day. These
  are the same objects R-F12 measured, so its result is the direct comparator.
- **Members:** the 22 `EFFECTS` families of `scripts/loop_background.py`, each at
  its SHIPPED candidate point (`run_specifications.GRIDS[rule][1]`). No grid
  search happens inside this study, which keeps the trial count to the arms
  below. Positions come from `run_specifications.SINGLE`, computed once per
  member and kept alive for the run (CL-297). The loader is
  `scripts/mc_f12_ensemble_rule.real_cells_kept_alive`, reused, not copied.
- **Spans:** the holdout is `holdout.boundary_for_dated` at the ruled 25%,
  reserved through `holdout.reserve_dated` under its own key
  (`cl1565-weighted-ensemble`), so the look is on the record. Inside
  development, FIT is the first 2/3 of bars and VALIDATE the rest, as R-F12
  §0.1 fixed them.
- **Net return of a fractional position p:** `r_t · p_{t−1} − (c/2) · |p_t −
  p_{t−1}|`. This is the F12 station's averaged-position charge as RATIFIED
  under CL-361 (dated note under addendum 1285), applied at the scalar rate.
  Positions are long/flat in [0, 1], as the families are.
- **Cost:** the registry's round trip for each instrument on the run day, from
  the fit-arms gate's lookup (`mc_fit_arms.registered_round_trip`). Each arm is
  also run at 0 and 160 bps, reported only and never used for the verdict.

## 2. The arms: SEVEN, all counted

Each arm's parameters are CHOSEN A PRIORI here; none is tuned on any span.

| arm | position at bar t (uses data through t−1 only) | basis of each parameter |
|---|---|---|
| **B** best single | the family with the highest FIT net Sharpe on this instrument, held unchanged through VALIDATE and HOLDOUT | R-F12's winner (pooled-style pick); the "best rule" comparator Bajgrowicz–Scaillet use |
| **V** equal-weight vote | mean of the 22 positions | the F12 station's object, across families instead of within one |
| **E99** exponential-forgetting weights | w_i ∝ max(0, S_i), where S_i is the exponentially forgotten sum of family i's own net returns at λ = 0.99; p = Σ w_i p_i, or flat when every S_i ≤ 0 | λ = 0.99 (half-life ≈ 69 bars) is the slowest of DMA's forgetting set in Hassanniakalager et al. 2021 §2.3 |
| **E95** the same at λ = 0.95 | as E99 | half-life ≈ 14 bars, the middle value of that set |
| **H1** Hedge / multiplicative weights | w_i ∝ exp(η · S_i^{0.99}), with η = 1/σ̂, where σ̂ is the cross-family sd of the S_i at t−1 | no source gives a learning rate for Hedge over trading rules (survey §4.1). η is CHOSEN A PRIORI to be scale-free and counted as a trial |
| **H10** Hedge at η = 10/σ̂ | as H1 | a tenfold sharper η: one a priori neighbour, counted |
| **CR** the seed paper's rule | weights updated each bar by Huang et al. 2023 eq. 15 (each rule's deviation from the cross-rule mean, scaled by the bar's range, times N−/N or N+/N), starting at 1/22; p = 1 if Σ w_i p_i > 0, else flat | the seed's own rule. Its eq. 15 prints *"if R i,t <0"* on both branches; the reward branch is read as R > 0, the only reading under which the stated invariant (weights sum to a constant) holds |

Trials: 7 arms × 5 instruments, all counted. B, V and the five weighted arms all
enter the SPA pool below, so nothing is selected outside it.

## 3. The verdict (fixed now)

Read ONCE, on the HOLDOUT, at registered costs.

- **Per instrument:** Hansen SPA (`hansen_spa.spa_test`) with
  `benchmark_returns` = B's holdout net stream. The candidate is the weighted or
  vote arm with the highest holdout mean, and the pool is the other five
  weighted/vote arms. Block length, resamples, seed and level are KC4's:
  `KC4_BLOCK_LENGTH` 5.0, `KC4_RESAMPLES` 10,000, `KC4_SEED`, and
  `kc4_verdict(alpha=KC4_SIGNIFICANCE_LEVEL)`.
- **Across instruments:** for each weighted arm, the paired mean over the 5
  instruments of (arm holdout net Sharpe − B holdout net Sharpe), with its se.

The applicable sentence is marked when the result is read:
1. **ADDS EDGE:** some weighted arm beats B by ≥ 1 paired se across instruments
   AND the SPA rejects at α = 0.05 on at least one instrument, with the planted
   gate GREEN. → An admission ask goes to Hussain with this evidence.
2. **EQUIVALENT:** no weighted arm differs from B by ≥ 1 paired se. →
   Weighting is selection re-expressed (Bajgrowicz–Scaillet §2.3 confirmed on
   our cells); recommend no admission.
3. **WORSE:** B beats every weighted arm by ≥ 1 paired se. → Recommend no
   admission.
4. Any other pattern is reported as MIXED, with no recommendation beyond "not
   shown".

## 4. The gate: planted worlds first, written and run before any real series

The synthetic families are 22 long/flat rules, each reading a noisy copy of one
of several latent drives. The truth of each world is measured in population,
not assumed.

- **P-world (persistent):** one family's drive carries the edge for the whole
  series. Truth: B should not be beaten.
- **R-world (rotating):** the edge moves to a new family every R bars, with R
  set to 4× E95's half-life so that forgetting can track it. Truth: a forgetting
  arm should beat B.
- **N-world (null):** no family carries edge.

Invariants:
- **K1:** on P-worlds no weighted arm beats B by ≥ 1 paired se in the mean over
  worlds.
- **K2:** on R-worlds the best forgetting arm (E95 or E99) beats B with paired
  t ≥ 2 over worlds, at a low cost (2.5 bps).
- **K3:** on N-worlds the SPA rejection rate at 0.05, with every arm counted,
  stays within 0.05 + 3 binomial se. Resamples are reduced for the worlds; the
  count is stated in the R24 literal and is the only departure from KC4's.
- **K4:** every arm reads only bars ≤ t−1. Checked directly: rerunning any arm
  with every return after t set to NaN leaves position t unchanged.

Plants (RED), each rebinding one function at the same worlds and seed as its
GREEN twin:
- `--plant-lookahead-weights`: weights are updated with bar t's own return before
  position t is set. Expected: K3 and K4 RED.
- `--plant-uncounted-trials`: the SPA is handed only the best arm chosen on the
  holdout, with an empty-but-one pool (a single reference arm). Expected: K3 RED.
- `--plant-cost-free-ensemble`: the weighted arms are charged nothing whatever
  the cost. Expected: K1 RED at the P-world's high cost.

## 5. Break-test before running (addendum 411's seven)

- **Reused holdout:** the holdout of these five series was read by R-F12 (the
  `fit_arms` reservation key). This study reads it again under its own key, and
  that is the honest limit. The verdict is therefore READ as a second look, and
  ADDS EDGE needs the SPA, not only the paired mean.
- **Hindsight labels:** none. Every weight uses returns through t−1 only (K4).
- **Small N per cell:** 5 instruments is small. The paired se is reported and
  EQUIVALENT is the expected reading at this n. A wider set of cached series is a
  stated LIMIT, not a reason to re-run until something passes.
- **Uncounted trials:** 7 arms, all in the SPA pool, all reported, no tuning.
- **Cost differences:** the registered costs per instrument (BTC at 160 bps
  round trip, read from the registry on the day), with 0 and 160 bps reported.
- **A settled ruling it re-opens:** none. CL-361 rules the station's charge and
  is reused as ruled. `shape_family_map`'s "never score" governs BINDING a
  family, and is not touched (survey §7).
- **An existing module it duplicates:** `spec_ensemble` (the within-family
  station) and `fit_arms` (pick vs combine). Their cost arithmetic and spans are
  reused, and the new object, cross-family weighted, exists in neither.

## 6. Determinism

One seed, threaded (`--seed`, fixed 20261223). `--run-on` is the recorded day,
and no clock is read in any path.

RULINGS: none taken.

## Dated correction, 2026-12-23 (A11), written BEFORE the gate was written or run — two design defects found by reasoning the arms through, no data read

1. **CR's update rule.** §2 said eq. 15's reward branch is "the only reading under which the stated invariant holds". ~~the only reading under which the stated invariant (weights sum to a constant) holds~~ That was wrong. With the influence factors N−/N and N+/N, no reading keeps the sum exactly constant. Read literally, eq. 13's sign (*"wi=wi− (Ri,t−¯Rt)/(max Ri,t−min Ri,t)"* for R < 0) RAISES the weight of a losing rule that is below the mean, which contradicts the paper's own words in §4.2: *"It is appropriate to reward a good rule by increasing its weight and penalize a bad rule by reducing its weight"*. The gate implements the stated intent: Δw_i = (R_i − R̄)/(max R − min R) × (N−/N if R_i < 0, N+/N if R_i > 0), no update when every rule shares one sign (*"the weight updating would not be triggered if all rules were profitable or non-profitable"*), and no update when the range is 0. Basis: the paper's own text, quoted; chosen a priori.
2. **The cost-free plant's target.** §4 said `--plant-cost-free-ensemble` turns K1 RED. On a P-world at a high cost, a weighted arm can legitimately beat B by trading less, so K1 at high cost is not a property the truth guarantees, and a plant aimed at it would be RED for the wrong reason. Corrected:
   - K1 is read at the low cost (2.5 bps) only.
   - A new invariant **K5**: every arm's net stream equals its gross stream minus (c/2)·Σ|Δp| on every world, to 1e-12.
   - The cost-free plant targets K5, its expected RED.

The arms, the spans, the verdict and the other invariants and plants are unchanged.

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real series is read

The gate is `scripts/mc_cl1565_weighted_ensemble.py` at 710562b2e, run with seed 20261223. Records:
- `research/data/R-CL1565-1/planted_first_run_710562b2e.json`
- `research/data/R-CL1565-1/plants_first_run_710562b2e.json`
- diagnostics `research/data/R-CL1565-1/diag_k2_k3.py` and `diag_block_length.py`, with their dated outputs.

**Planted gate: NOT GREEN. K2 is RED.**

| invariant | result |
|---|---|
| K1 P-worlds, no arm beats B by 1 se | OK. Every weighted arm LOSES to B by 0.75–1.18 Sharpe (t −9 to −13) |
| K2 R-worlds, the better forgetting arm beats B with t ≥ 2 | **RED**: E95 +0.104, se 0.080, t 1.29 |
| K3 N-worlds, SPA rejection ≤ 0.05 + 3 se | OK at its edge: 0.095 against a bound of 0.0962 |
| K4 causality | OK |
| K5 charge identity | OK |

**Plants: all three RED on their target.** Lookahead turns K4 RED (and K3 goes to 1.0). Uncounted trials turns K3 RED at 0.13. Cost-free turns K5 RED.

**The diagnostics, and what they show:**
- **D2: forgetting does not find the working rule at this signal strength.** The planted families run at a population Sharpe of 1.12 while active (persistent world) or about 0.3 each (rotating world, oracle 1.33).
  - Re-drawn at the 56-bar rotation, E95 gains +0.235 (se 0.125, t 1.88), so it again misses t 2.
  - At a 276-bar rotation (4 × E99's half-life), every forgetting or Hedge arm is within one se of B (E99 +0.064, t 0.67), and V and CR LOSE to B (t −2.4, −2.5).
  - Slower rotation does not help. With 22 families, the forgotten sums are dominated by the 18–21 families that carry no edge.
  - This is Bajgrowicz & Scaillet's out-of-sample finding reproduced in a world built to favour weighting, verbatim §5: *"investors could not have reasonably anticipated which rules would generate positive returns"*.
- **D1/D3: K3's 0.095 is not a defect in the judge.**
  - It reads 0.095 at zero cost too, so cost savings do not explain it, although V trades 20 times a year against B's 57.
  - The arm-minus-B differential has autocorrelation ≈ 0 at lags 1, 5, 10 and 20 (−0.003 to −0.006). That is expected: null returns are i.i.d., so a persistent position does not make the product persistent.
  - On a fresh draw of 200 null worlds, KC4's block length 5 rejects 0.025. Longer blocks reject MORE (20: 0.05; 50: 0.08), so a short block is not the cause.
  - Pooled over the three null draws, the rate is 43/600 = 0.072.
  - R4 routing, step 5 (the store of what happened) answered: sampling variation across world draws, at a 300-resample p-value resolution. **No fault is logged.**

**What this does to the verdict rule (§3).** ADDS EDGE requires the gate GREEN, and the gate is not GREEN on K2, its POWER invariant. A real-data reading therefore cannot return ADDS EDGE. An EQUIVALENT reading would be uninformative about a rotating edge, because the planted gate shows the arms cannot find one even where it exists. A WORSE reading stays informative, as K1 shows weighted arms can lose to B by a lot. The real measurement is still run as pre-registered, because the K1 direction is a real question on our series. The verdict is read with this paragraph attached. The gate is NOT re-tuned, the world is not re-planted, and the K2 bar is not moved (R3).

## The real measurement, 2026-12-23 (A11) — read once, and the verdict by the fixed rule

The run is `scripts/mc_cl1565_weighted_ensemble.py --real --run-on 2026-12-23` at ~~a278c2aa0+~~ 6c27b7ab5 (the reservation-recording edit, committed before it; SHA corrected 2026-12-23 by git log on the script). Record: `artifacts/cl1565_sim1/real_2026-12-23.json`. The look is recorded in the live `data/trials/holdout_reservations.jsonl`: every instrument shows `recorded=True` at its boundary.

**Departures from §1, stated:**
- `EFFECTS` now holds **29** families, not the 22 §1 named. §1 named the tuple as it stands on the run day, so all 29 were used.
- All five series now carry a registered cost; none was excluded. Round trips: AMD 13.7, BTC **180.0** (the registry's total, which includes more than the 160 bps commission), EURUSD 8.4, SPY 11.7, XAUUSD 13.5 bps.

**Holdout net Sharpe at the registered cost:**

| | B (family) | V | E99 | E95 | H1 | H10 | CR | SPA cand., p_consistent |
|---|---|---|---|---|---|---|---|---|
| AMD | 0.50 (rsi2_trend) | 0.71 | 0.52 | 0.66 | 0.60 | 0.64 | 0.75 | CR, 0.079 |
| BTC | 0.50 (breakout) | −0.25 | −0.29 | −0.65 | −0.07 | −0.25 | 0.39 | CR, 0.412 |
| EURUSD | −0.33 (breakout) | −0.37 | −0.37 | −0.67 | −0.42 | −0.22 | −0.18 | V, 0.562 |
| SPY | 0.68 (rsi2_trend) | 0.52 | 0.13 | 0.05 | 0.34 | 0.15 | 0.65 | CR, 0.180 |
| XAUUSD | 0.67 (ma_crossover) | 0.54 | 0.55 | 0.36 | 0.52 | 0.60 | 0.65 | CR, 0.505 |

**Paired over the 5 instruments, arm − B (mean, se, t):**
- V −0.18, 0.16, −1.14
- E99 −0.30, 0.16, −1.89
- E95 −0.46, 0.22, −2.13
- H1 −0.21, 0.12, −1.84
- H10 −0.22, 0.18, −1.23
- CR +0.05, 0.07, 0.72

**The SPA does not reject on any instrument.**

**CR degenerates to buy-and-hold.** Its holdout Sharpe is IDENTICAL at zero and at the registered cost on all five series, so it never changes position in any holdout. Its position is 1 whenever the weighted sum of long/flat family positions is positive, which is almost always, so CR's figures are a long-only holding, not a weighting result. Its "equivalence" to B says buy-and-hold ≈ the best single family on these five holdouts, and nothing about the seed paper's weighting.

**The verdict by §3: the applicable sentence is 4, MIXED.** Four of the five weighted arms (E99, E95, H1, H10) are WORSE than B by ≥ 1 paired se, and CR is within 1 se. Sentence 3 (WORSE) needs every weighted arm down, and CR is not, so it does not apply as written. Sentence 4 reads "not shown".

**Triangulated reading (step 15).**
- The three legs AGREE that performance-weighting across the hunted families does not add edge:
  - **Literature (A):** Bajgrowicz & Scaillet. Weighting ≈ keeping fewer rules, and the winners do not persist.
  - **Planted gate:** even in a world built for it, forgetting arms cannot find the rotating edge (K2 RED, t 1.29 and 1.88), and they lose heavily when the edge is persistent (K1).
  - **Our five series:** the forgetting and Hedge arms LOSE to the best single family, by 0.21 to 0.46 Sharpe (t −1.2 to −2.1), at registered cost and also before cost on BTC and SPY.
- The one positive source (Hassanniakalager et al., DMA, E) never compared against the best single rule, and our measurement does make that comparison.
- **Disagreement:** none that changes the reading. CR's +0.05 is buy-and-hold, not weighting.

**Recommendation (for Hussain, through amos-assistant): do NOT admit a performance-weighted cross-family ensemble to the family set.** It is not new search space: on our series it is a worse re-expression of the selection the judge already makes. The limits, stated:
- 5 instruments, the CL-18 set, read a second time on holdouts R-F12 had already read;
- CR's weighting is untestable on long/flat families, because it collapses;
- the DMA form of Hassanniakalager et al. (a Bayesian regression on signals) was approximated by forgetting-weighted net returns, not reproduced.

**Simulation leg:** scripts/mc_cl1565_weighted_ensemble.py

**Agreement:** the literature leg, the planted gate and the measured on this tree leg (derived from data: CL-18's five cached series, registered costs) agree that the technique adds no edge over the best single family; the one disagreement is named in the reading above.


### Graded sources this note stands on (grade first; each read in full, survey legs of 2026-12-23)

| grade | source | read |
|---|---|---|
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
| A | Sullivan, Timmermann & White 1999, J. Finance, doi 10.1111/0022-1082.00163 | full text (relayed), survey §4.5 |
| A | Henderson et al. 2018, arXiv 1709.06560v3 (seed variance; replicated) | full text, survey §4.3 |
| A | Krauss, Do & Huck, EJOR 2017 (working paper FAU DP 03/2016) | full text, survey §4.2 |
