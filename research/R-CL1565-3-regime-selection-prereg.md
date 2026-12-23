# R-CL1565-3 — Step 1: pre-registration of simulation 3, regime-conditioned selection among the hunted families, against the best single family held unconditionally

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE).
Survey `research/R-CL1565-algo-ml-family-set-survey.md` §6, item 3. RESEARCH ONLY:
this note is committed BEFORE the gate `scripts/mc_cl1565_regime_selection.py` is
written. Nothing is admitted and the judge is unchanged.*

## 0. The question and why

The survey found that no source tests regime-based SELECTION AMONG rule families
against the same families held unconditionally. Every source read timed one
asset's exposure instead (survey §4.4). The estate has a causal labeller, so it
can measure this directly. Our own prior is weak: R-CL04 found that even
HINDSIGHT regime tiers beat only 72% of placebo rotations.

## 1. Objects

The five series, the families, the spans, the `_charge` and the registered costs
are as in simulations 1 and 2.

**Labels:** `runtime/regime_estimator.filtered_labels` at its defaults:
- `vol_quantile` 0.70;
- `min_history` 252;
- `depth` = `THRESHOLD_DEPTH_BARS` (1008), the ruled causal labeller (CL-171).

It emits three states: `LOW_VOLATILITY_RANGE`, `VOLATILE_DRAWDOWN` and
`VOLATILE_ADVANCE`. **Delay:** position t uses the label of bar t−1 (the survey's
≥ 1-bar delay). A bar with no label (inside `min_history`) takes B's family.

## 2. The arms: THREE, a priori

| arm | position at t | basis |
|---|---|---|
| **B** | the best single family on FIT net Sharpe, held unconditionally | the comparator |
| **RS** | the family with the best FIT net Sharpe among the FIT bars whose lagged label equals the state of t−1. A state with fewer than 60 FIT bars falls back to B's family | the selection the survey asked about; 60 bars ≈ a quarter, chosen a priori so that no state is judged on a handful of bars |
| **RSF** | as RS, but FLAT in a state whose best FIT Sharpe is ≤ 0 | the "stand aside" variant, which is the form regime timing takes in Shu, Yu & Mulvey |

**Placebo:**
- RS is recomputed with the label sequence CIRCULARLY SHIFTED by 20 offsets.
- The offsets are drawn from the seed and lie in [n/10, 9n/10].
- A shift keeps each state's durations and frequencies but destroys their timing.
- This placebo is reported, never counted as a trial. Its basis is the placebo
  rotation of R-CL04.

**Trials:** RS and RSF on each of 5 instruments, all in the SPA pool.

## 3. The verdict (read ONCE on the HOLDOUT, at registered cost)

- **Per instrument:** KC4's SPA. The candidate is the better of RS and RSF on
  the holdout mean, the pool is {RS, RSF}, and the benchmark is B.
- **Across instruments:** the paired mean of (arm − B) holdout net Sharpe, and
  the share of the 20 placebos whose paired mean RS beats.

The sentences:
1. **ADDS EDGE:** RS or RSF beats B by ≥ 1 paired se, AND the SPA rejects on at
   least one instrument, AND RS beats ≥ 19 of 20 placebos, AND the gate is GREEN.
2. **EQUIVALENT:** neither arm differs from B by ≥ 1 se.
3. **WORSE:** both arms are below B by ≥ 1 se.
4. **MIXED:** any other pattern.

## 4. The gate: planted worlds first

The families are as in simulation 1. Returns are given volatility REGIMES:
- the bar sd is 0.006 in a calm block and 0.015 in a volatile block;
- block lengths are geometric with mean 120 bars;
- closes are built from the returns, so the labeller reads them.

The worlds:
- **S-world (switching):** family 0's drive carries the edge in volatile blocks,
  and family 1's in calm blocks. MU is scaled with each block's sd, so the
  per-bar signal-to-noise matches simulation 1. Truth: RS should beat B.
- **P-world:** family 0's drive in every block. Truth: RS should not lose by
  much.
- **N-world:** no edge.

The invariants, all read at 2.5 bps:
- **K1:** on P-worlds RS does not trail B by ≥ 2 paired se.
- **K2:** on S-worlds RS beats B with paired t ≥ 2. This is the power invariant.
- **K3:** on N-worlds the SPA rejection rate is ≤ 0.05 + 3 binomial se, with 300
  resamples on the worlds.
- **K4:** causality. Replacing returns after t0 leaves RS's positions through
  t0 unchanged.
- **K5:** the charge identity.

Plants (RED):
- `--plant-hindsight-labels`: `smoothed_labels` (the whole-series quantile)
  replaces the filtered labels. Expected: K4 RED.
- `--plant-uncounted-trials`: the SPA pool is the chosen arm alone. Expected:
  K3 RED.
- `--plant-cost-free`: RS and RSF are charged nothing. Expected: K5 RED.

**World counts:** 20 S, 20 P and 150 N worlds of 3000 bars.

## 5. Break-test before running

- **Reused holdout:** this is the fourth look at these five holdouts, all
  recorded. ADDS EDGE needs the SPA AND the placebo rank, not the paired mean
  alone.
- **Hindsight labels:** filtered labels only, with a one-bar delay. The plant
  proves the gate sees a hindsight labeller.
- **Small N per cell:** per-state FIT samples can be thin, so the 60-bar
  fallback applies. The count of states on fallback is reported per instrument.
- **Uncounted trials:** 2 arms × 5 instruments, and the placebos are not
  trials.
- **Cost differences:** every switch of family is charged by `_charge`, and
  turnover is reported.
- **A settled ruling it re-opens:** `shape_family_map`'s *"MECHANISM DECIDES —
  NEVER SCORE, NEVER REGIME"* governs which family a SHAPE binds to. RS chooses
  WHICH family's position to hold by regime, a different object, stated so the
  simulation is not read as re-opening it. Whether a regime-switched family is
  admissible at all is Hussain's call if this ever reaches ADDS EDGE.
- **An existing module it duplicates:** `filtered_labels` is reused, never
  copied. R-CL04's regime sizing multipliers scale size, not family choice.

## 6. Determinism

Seed 20261223. Placebo offsets come from `random.Random(seed + instrument index)`.
No clock is read.

RULINGS: none taken.

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real series is read

The gate is `scripts/mc_cl1565_regime_selection.py` at cb19dc074, run with seed 20261223. Records are in `research/data/R-CL1565-3/` (`planted_first_run_cb19dc074.json` and `plants_first_run_cb19dc074.json`).

**Planted gate: NOT GREEN.**

| invariant | result |
|---|---|
| K1 P-worlds, RS not below B by ≥ 2 se | **RED**: RS −0.41 (se 0.16, t −2.66), RSF −0.44 |
| K2 S-worlds, RS beats B with t ≥ 2 | **RED**: RS −0.10 (t −0.74), RSF −0.09 |
| K3 null SPA rejection | OK: 0.073 against a bound of 0.103 (150 worlds) |
| K4 causality | OK |
| K5 charge identity | OK |

**Plants.**
- Hindsight labels: RED on K4.
- Cost-free: RED on K5.
- **Uncounted trials: NOT RED.** The pool is two arms, RS and RSF, which differ only in the flat states, so they are nearly the same series. Deflating the search over them changes almost nothing, and handing the SPA one of them inflates nothing.
- This is a property of a two-arm, near-duplicate pool. It is recorded as this gate's limit, not re-tuned: K3's GREEN reading stands on its own measurement and does not depend on the plant.

**What K1/K2 say (the finding, not re-tuned, R3).**
- Choosing the best of the families separately within each regime state splits the FIT sample three ways.
- Each state's choice is the maximum of 29 noisy Sharpes over a third of the bars.
- In the switching world the right family exists in each state, yet RS does not beat B. Where the edge does not depend on the regime (the P-world), RS LOSES 0.41 to the noise of choosing per state.
- This is the break-test's "small N per cell" made concrete. It also agrees with our own R-CL04, where even hindsight tiers beat only 72% of placebos.

## The real measurement, 2026-12-23 (A11) — read once, and the verdict by the fixed rule

The run is at the commit after cb19dc074, which recorded the planted results. Record: `artifacts/cl1565_sim3/real_2026-12-23.json`. Reservations are recorded on all five series, and no state fell back to B's family.

Holdout net Sharpe, B against RS (RSF is identical to RS on all five, because no state's best FIT Sharpe was ≤ 0), with turnover per year in brackets:

| series | B (family) | RS | RS's state map (low vol / volatile advance / volatile drawdown) |
|---|---|---|---|
| AMD | 0.50 (rsi2_trend) [16] | 0.09 [16] | bollinger_squeeze / stoch_rsi / hull_ma |
| BTC | 0.50 (breakout) [10] | 0.64 [11] | breakout / dead_cat / volume_spike |
| EURUSD | −0.33 (breakout) [11] | −0.56 [13] | ts_momentum / rsi2_trend / breakout |
| SPY | 0.68 (rsi2_trend) [18] | 0.80 [7] | ts_momentum / rsi2_trend / rsi2_trend |
| XAUUSD | 0.67 (ma_crossover) [1.5] | 0.92 [14] | ts_momentum / log_corridor / vcp |

**Results:**
- Paired over the 5 series, RS − B is −0.03 (se 0.125, t −0.24).
- The SPA rejects nowhere: best p 0.093 on SPY, 0.12 on BTC.
- RS beats all 20 circular-shift placebos.

**The verdict by §3: the applicable sentence is 2, EQUIVALENT.**

**Reading.**
- The placebo rank says the causal labels' TIMING carries information: the same procedure on misaligned labels does worse on every shift. But the gain is absorbed by the noise of choosing per state, and RS lands level with B (t −0.24).
- The planted gate's K2 RED means this EQUIVALENT cannot rule out a regime edge that per-state best-of-29 selection lacks the power to find. Its K1 RED means that, where the edge is not regime-dependent, the procedure costs Sharpe.
- **Agreement:** literature (none tests family selection; timing evidence is E-grade only), the planted worlds (no power, a cost when the edge is persistent), our series (level with B), and our R-CL04 (weak). **Disagreement:** the placebo rank, the one positive signal. It is carried as a LEFTOVER, not a recommendation.

**Recommendation (for Hussain, through amos-assistant): do NOT admit regime-conditioned family selection in this form.**
- **The open question it leaves:** a form that does not split the sample, such as a shrunk per-state choice or fewer candidate families per state, is a different arm and would need its own pre-registration.
- It is not proposed until something gives a reason to expect it to clear the per-state noise.

**Simulation leg:** scripts/mc_cl1565_regime_selection.py

**Agreement:** the literature leg, the planted gate and the measured on this tree leg (derived from data: CL-18's five cached series, registered costs) agree that the technique adds no edge over the best single family; the one disagreement is named in the reading above.


### Graded sources this note stands on (grade first; each read in full, survey legs of 2026-12-23)

| grade | source | read |
|---|---|---|
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
| A | Sullivan, Timmermann & White 1999, J. Finance, doi 10.1111/0022-1082.00163 | full text (relayed), survey §4.5 |
| A | Henderson et al. 2018, arXiv 1709.06560v3 (seed variance; replicated) | full text, survey §4.3 |
| A | Krauss, Do & Huck, EJOR 2017 (working paper FAU DP 03/2016) | full text, survey §4.2 |
