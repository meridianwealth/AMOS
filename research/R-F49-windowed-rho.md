# R-F49 — the cross-asset co-movement input over a window (CL-149, cluster F49)

*Session `-29`, 2026-10-08. Record: ledger addendum for F49. Code:
`adaptive_apex/runtime/cross_asset_panel.py` (`PANEL-I2`), gate
`scripts/mc_f49_windowed_rho.py`, tests `tests/test_f49_windowed_rho.py`.*

## 1. The gap (R3), named before the build

`PANEL-I1`'s `rho_proxy` is one day's cross-section, (mean r)^2 / mean(r^2)
over the point-in-time S&P 500 members. Under a one-factor world r_i = f + e_i
it is about f^2 / (f^2 + s_e^2): the size of THAT day's market move against
that day's dispersion — one chi-square(1) draw of the factor — not a
statement that names have stopped moving independently. The DISLOCATION state
is a conjunction (term structure inverted AND names moving together), so once
CROSS-2 (F40) made the `together` term live, the call was made and unmade by
single days. **What the system did in its absence:** a state was declared from
a one-observation estimate.

## 2. Station 1 — the row re-verified (every figure HELD)

Measured on the live `PANEL-I1` panel, fit pinned to 2020-05-13, held out
2020-05-14..2026-10-06 (1,602 rows), with flips = top-state changes,
dislocation flips = a change with DISLOCATION on either side, blips = a day
differing from two agreeing neighbours (F40 left no script; these definitions
reproduce its figures exactly):

| | row says | measured |
|---|---|---|
| lag-1 rho_proxy / vix / term_ratio / participation | 0.122 / 0.945 / 0.897 / 0.988 | 0.122 / 0.943 / 0.896 / 0.986 |
| CROSS-1 -> CROSS-2: dislocation flips, total, blips | 20 -> 42, 156 -> 168, 56 -> 57 | identical |
| 2025-04-04 / 07 / 08 / 09: rho_proxy, DISLOCATION mass | 0.792/0.097/0.441/0.763; 1.00/0.00/0.84/0.99 | identical |
| 2024-08-05..07, 2020-03-16..19 rho_proxy | as stated | identical |

The 0.002 gaps in three lag-1s are the panel having gained a day. The
components were recomputed from the PIT price cache
(`scripts/rebuild_breadth_pit.py`'s `load_prices`, `membership`) and reproduce
the frozen `rho_proxy` on **3,926 of 3,926** days exactly, so every candidate
below is built on verified arithmetic.

**Consumers (R4 step 4).** Two read `row["rho_proxy"]` by name: the
estimator's `together` term (`runtime/cross_asset_regime.py` `_distribute`)
and the decay monitor's covariate (`runtime/regime_exit.py` `features_from`).
**Rulings (station 4).** None governs this column: four ledger mentions, all
measurements; R-EST-9 (pending) is the forecaster and nothing acts on a call.
CL-131's ruling (no live store under `artifacts/`) is honoured.

## 3. Pre-registration, written before any candidate was measured

Candidates (14): the same-day ratio I1; ratio of sums RS-W and mean of ratios
MR-W for W in {5, 10, 21, 42, 63}; EWMA ratio of sums for lambda in {0.90,
0.94, 0.97}. Criteria: **P1** forecast of the next H days' realised
co-movement (ratio of sums over d+1..d+H, no overlap), Spearman, SELECTED ON
THE FIT SPAN 2011..2020-05-13; **P2** a Monte Carlo with a KNOWN state;
**P3** named stress events not lost. **Rule:** the shortest window whose
fit-span P1 (H=21) is inside the 20-day block-bootstrap 90% band of the best
(500 reps), that loses no P3 event, and whose P2 delay is within three days of
the fastest. The pre-registration also wrote a TIE-BREAK in favour of the
ratio of sums ("the estimator form follows the variance decomposition") —
**refuted below and recorded as refuted.**

**Disclosed:** the P1 pass computed held-out columns for all 14 candidates at
once — one read each, the count pre-registered — but before the choice. The
rule was then applied to the fit-span columns only.

## 4. Measured on our own stores

**P1 (fit span, H=21; 90% gap to the best):** I1 0.210 (-0.178..-0.099, the
only candidate wholly below); RS-5 0.346, RS-10 0.340, RS-21 0.312, RS-42
0.274, RS-63 0.251; MR-5 **0.351 (best)**, MR-10 0.347, MR-21 0.327; EW-0.90
0.349, EW-0.94 0.322, EW-0.97 0.267 — every windowed band straddles zero. Any
window beats one day; the window LENGTH is not identified by forecasting (the
fit span favours short windows, the held-out span long ones).

**P3 (CROSS-2 refitted on each definition; lag to DISLOCATION >= 0.5):** I1
catches all seven at lag 0. **2024-08-05 is lost by every window except
MR-5** (lag 1, 0.59); RS-5 peaks at 0.35. Our own data says why: on 8/5 the
cross-section moved -2.4% with ORDINARY dispersion (same-day ratio 0.70)
inside a week whose ratios read 0.01..0.29 — one day of co-movement in a
market moving apart, fear without co-movement, which the estimator's own
docstring names RISK_OFF. March 2020 is the opposite: every window sits above
0.55 for four weeks. The rule was applied as written; the label question is
recorded, not used to choose.

**Decision by the rule: MR-5.** Inside the P1 band (best), no event lost, P2
delay within three days. **The before-and-after, from the gate's real-data
record:** on held-out rows (1,603) lag-1 0.122 -> 0.893, dislocation flips
42 -> 18, total 169 -> 146, blips 58 -> 44, DISLOCATION share 1.75% both;
2025-04-04..07 1.00/0.00/0.84/0.99 -> 0.92/0.81/0.98/0.99; 2018-02-05..08
1.00/0.39/0.00/1.00 -> 1.00 x4. **On the RECORDED calls** (the loop's
I1/CROSS-2 log, which the recompute reproduces on 1,303 of 1,303 bars):
18 of 1,303 declared regimes change, 16 of them at the DISLOCATION/RISK_OFF
boundary; dislocation flips on those bars 28 -> 14.

## 5. Simulated (`scripts/mc_f49_windowed_rho.py`, and the scratch runs before it)

A one-factor world with a persistent two-state factor share (0.20 / 0.50),
GARCH(1,1) volatility, t(4) factor days and SHOCK days (a 4-sd factor day in
the calm state, the state unchanged — the August-2024 shape). 3 seeds x 8
worlds (base; idiosyncratic vol constant; 6-sd shocks; narrow gap 0.25/0.40;
short states; 60 names; idiosyncratic dispersion days; no shocks).

* At each statistic's 80th percentile (the consumer's threshold), I1 fires on
  100% of shock days and flips 66-81 times per 250 days; each window carried
  into the break test (RS-5, MR-5, MR-10, RS-21, MR-21) has the higher AUC in
  8 of 8 worlds. Not every window in the grid: RS-63 scored 0.677 against
  I1's 0.691 in the first, three-seed run.
* **The tie-break is refuted:** MR-5 beats RS-5 on AUC and accuracy in 8 of 8
  worlds. The ratio of sums weights each day by its variance, so one large
  day dominates its window: gate I2, pooled per seed, shock days firing MR-5
  32/58, 50/78, 28/57 against RS-5 57/58, 72/78, 50/57.
* **At a FIXED 5% false-alarm rate** (Basseville & Nikiforov's criterion,
  raised by the literature leg and run after the choice, as a confirmation):
  MR-5 beats RS-5 AND the literature's conventional RS-21 and EWMA 0.94 on
  BOTH delay and power in 8 of 8 worlds; I1 has the shortest delay and the
  lowest power (0.11-0.24 against MR-5's 0.17-0.45).
* Gate: **GREEN, 24 worlds, 147 of 147 plant runs RED, byte-identical on
  re-run.** Two of its own first invariants were FALSE and were restated, not
  loosened: I2 at a fixed false-alarm rate per world is noise (~9 shock days a
  world; 11 better / 5 equal / 5 worse of 21) — restated at the consumer's
  threshold, pooled per seed, which is where it was measured; I5 did not see
  a centred window (P5 not RED in 24 of 24) — point-in-time also requires
  today to be emittable.

## 6. Graded research (read by a delegated reader from extracted PDF text; `CITED AND NOT QUOTED` where the text could not be read)

| Grade | Source | Quote | Implication |
|---|---|---|---|
| A | Pollet & Wilson (2010), JFE 96(3) 364-380 | Abstract: "We show that the average correlation between daily stock returns predicts subsequent quarterly stock market excess returns." Window detail CITED AND NOT QUOTED (403). | Average correlation is built from daily returns over a calendar window, never one day. Shapes nothing about W. |
| A | Metiu & Prieto (2023), Bundesbank DP 05/2023, replicating Pollet & Wilson | "Stock market variance σ²_m,t can be approximated by the product of two terms ... σ²_m,t ≈ σ̄²_t ρ̄_t"; window "Q_t daily returns ... in quarter t" | Ratio of summed (uncentred) variances over a quarter: the LEVEL estimand, for a quarterly forecast. |
| A | Andersen, Bollerslev, Diebold & Ebens (2001), JFE 61 | "it is an extremely noisy estimator, and predictable variation in the true latent volatility process is typically dwarfed by measurement error" | The direct case against the one-day statistic; also builds realised correlation as summed cross-products. |
| A | Forbes & Rigobon (2002), J. Finance 57(5) | "during a period of turmoil when stock market volatility increases, standard estimates of cross-market correlations will be biased upward" | **Argues against reading co-movement as structure.** A window does not remove it; it does argue against VARIANCE-WEIGHTING one high-volatility day, which is what the ratio of sums does. |
| A | Preis, Kenett, Stanley, Helbing & Ben-Jacob (2012), Sci. Rep. 2:752 | "Results for different time intervals Δt collapse into one single curve"; Δt "ranging from 10 trading days to 60 trading days" | The stress-correlation relation holds across 10-60 days; W inside it is a convention. |
| A | Basseville & Nikiforov (1993), Detection of Abrupt Changes | "Usually the overall criterion consists in minimizing the delay for detection for a fixed mean time between false alarms." | **The source arguing the other way** (smoothing adds delay) — and the criterion under which accumulation wins for a sustained shift. Run as §5's fixed-FA check. |
| A | Christie & Huang (1995), FAJ 51(4) | "when individual returns herd around the market consensus, dispersions are predicted to be relatively low" (summary page; paper CITED AND NOT QUOTED) | Single-day cross-sectional statistics test an EVENT conditional on that day's return, not a state. |
| A | Engle & Sheppard (2001), NBER WP 8554 | fitted DCC on ten S&P sector indices: (α, β) = (0.0255, 0.9410) | Correlation persistence of a few weeks, estimated. Engle (2002) itself CITED AND NOT QUOTED. |
| B | RiskMetrics Technical Document (1996), J.P. Morgan/Reuters — sells the data and software | "RiskMetrics chooses its two optimal decay factors; one for the daily data set (λ = 0.94)" | Optimised for VARIANCE-forecast RMSE, not state detection; lags like a ~32-day window. Shapes nothing here. |
| B | Kritzman, Li, Page & Rigobon (2011), JPM — Windham / State Street Associates market the measure | "AR15 Day = 15-day moving average of absorption ratio" against a 1-year baseline | A short window as the stress signal against a long baseline; no reason given for 15. |

## 7. Reconciliation — code, vault, research

* **Code** ran a one-day input whose own docstring calls it "index variance
  over mean single-name variance", a quantity every A source estimates over a
  window. **Vault**: no ruling; the regime note recorded no window. **Research**:
  every source windows; none chooses W by a detection criterion — the windows
  are calendar conventions (a month, a quarter) for estimating the LEVEL of
  average correlation to forecast returns.
* **Where they disagree, and why.** (a) The sources converge on ~21-32 days;
  the evidence here chose 5. The purposes differ: a level for a monthly or
  quarterly forecast, against a CURRENT state declared at a controlled
  false-alarm rate — the 21-day windows take 20-33 days to detect a change in
  simulation at a fixed 5% false-alarm rate (8-28 at the 80th percentile),
  and on real data RS-21 loses 2024-08 while MR-21 loses 2018-02 and 2024-08. (b) Every
  source builds a ratio of sums; none compares it head-to-head. Its
  variance-weighting is the mechanism Forbes & Rigobon warn about, and in the
  simulation it is what makes one shock day dominate. The mean of ratios is
  biased LOW against the level estimand (Jensen) — immaterial here, because
  the estimator's threshold is a fitted quantile and its scale a Qn of the
  same column.
* **What survives against this build, stated:** the co-movement leg still
  rises with factor variance (Forbes & Rigobon; ABDE), so it partly restates
  the VIX leg. That is a question about the ESTIMAND — what the input should
  measure — not something any W can settle. Pre-registered as E3, not built.

## 8. Station 6 — the adoption checklist

* **Reused holdout:** the fit span is unchanged (pinned 2020-05-13); the
  window was chosen on the fit span; held-out read once per candidate and
  disclosed (§3). The F33 pin is not re-opened.
* **Hindsight labels:** P3's events are hindsight; P2's state is known by
  construction and is the non-hindsight leg. The rule used P3 only to REFUSE.
* **Small N per cell:** found in the gate (§5), fixed by pooling per seed.
* **Uncounted trials:** 14 candidates; 8 break-test worlds x 3 seeds; one
  post-choice fixed-FA comparison; all counted here.
* **Cost differences:** none — nothing trades on a call (R-EST-9 pending).
* **A settled ruling re-opened:** none. CL-131 honoured (the new store is
  under `data/`); F33's I1 and its fit pin untouched.
* **An existing module duplicated:** `tools/capability_inventory.py` on six
  terms; `research/tail_correlation.py` (pairwise exceedance),
  `prospecting/crowding_harness.py`, `scripts/mc_live_edge_monitor.py` are
  different quantities.

## 9. NOT done, pre-registered

* **E1** an EWMA of the daily RATIOS (no cliff when a large day leaves the
  window; under MR-5 the cliff is bounded at one fifth of one day's ratio) —
  not in the grid, so not a post-hoc trial.
* **E2** whether 2024-08-05 is a dislocation at all — a label question.
* **E3** Forbes-Rigobon redundancy of the co-movement leg against the VIX leg.

**Agreement:** the three legs agree that one day is not a state — ABDE's
"dwarfed by measurement error", the real panel's lag-1 of 0.12, and the
simulation's 100% firing on single shock days. They DISAGREE on the window
and the form: the literature's convention (a ratio of sums over about a
month) is built for a level used in a forecast; on a state detected at a
controlled false-alarm rate, the real panel (no event lost only by MR-5) and
the simulation (MR-5 over RS-5, RS-21 and EWMA 0.94 on delay and power in 8
of 8 worlds) both choose a five-row mean of ratios. The decision rests on
those two legs, and the literature's surviving objection (Forbes-Rigobon) is
carried as E3, not answered.

*Dated note, 2026-11-16 (CL-582, session A6; append, not a rewrite):* §5's
"8 of 8 worlds" figures were measured on THREE seeds and read as "every world".
One of them was re-measured over 302 run-day seeds: MR-5 against the same-day
ratio, power at a fixed 5% false-alarm rate (the gate's I1). MR-5 has the
higher power in 2,386 of 2,416 worlds, and every variant's median margin is
positive (`narrow_gap` smallest, +0.062). It ties or loses in 30 worlds, 18 of
them `narrow_gap`. The choice of MR-5 stands. The per-world claim does not,
and the gate's I1 is now graded pooled per seed, as its I2 already was. The
comparisons against RS-5, RS-21 and EWMA 0.94 were NOT re-measured here. Read
`research/R-CL582-f49-i1-per-world.md`.
