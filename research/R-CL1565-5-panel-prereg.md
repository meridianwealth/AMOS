# R-CL1565-5 — Step 1: pre-registration of the PANEL re-run of simulations 1 and 3, so that a gain of 0.1 Sharpe can be seen or ruled out

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE).
Why this exists: `research/R-CL1565-algo-ml-family-set-survey.md` §10 (dated
2026-12-23) — at N = 5 the minimum detectable difference is 0.19-0.60 Sharpe, so
simulation 1's reading cannot rule out a small gain. RESEARCH ONLY: this note is
committed BEFORE the gate `scripts/mc_cl1565_panel.py` is written and before any
panel series' returns are read. Nothing is admitted and the judge is unchanged.*

## 0. The question

Do the arms of simulation 1 (performance-weighted ensembles) and simulation 3
(regime-conditioned selection) beat the best single family, chosen on fit, by
**0.1 Sharpe or more**, measured on enough series that the answer is either a
detection, a rejection, or an interval inside ±0.1 — and say INCONCLUSIVE when it
is none of these, rather than reading a non-detection as equivalence.

## 1. The panel: fixed by rule, before any return is read

**Rule (chosen a priori):** every series in the live cache
(`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/cache`) with a
`<stem>_ohlcv.csv` or `<stem>_daily.csv`, read through
`scripts/mc_fit_arms._cached_series` (the loader sims 1-3 used), with **at least
2,252 bars** (`run_specifications.WARMUP` 252 + 2,000), **excluding CL-18's five**
(AMD, BTC-USD, EURUSD, SPY, XAUUSD — their validate spans were read in sims 1-3).

- Basis of 2,000: with §46.9's `HOLDOUT_FRACTION` 0.25 and sims 1-3's fit share
  2/3, it leaves a test span of 500 bars (two years daily), chosen a priori so a
  per-series Sharpe is not dominated by its own sampling error.
- Counted 2026-12-23 from bar counts only (no return read): **≈1,038 series**
  (US 668, FX 157, crypto 141, non-US equity 77, less the five). The run records
  the exact list and its count; a series whose families cannot be computed is
  named in `skipped`, never dropped silently.
- **Kinds** by suffix: `.US` → US; `.FOREX` → FX; `_CC` → CC; any other → NONUS.

## 2. Spans: the HOLDOUT IS NOT READ

`dev = holdout.boundary_for_dated(rows).index` (§46.9's one owner).
**fit = [0, ⌊2/3·dev⌋)**, **test = [⌊2/3·dev⌋, dev)**. The holdout `[dev, n)` is
never read and **no reservation is written** — 1,000 instruments' holdouts are not
spent on a research question (break-test item "reused holdout", §5). Every
selection (B's family, weights' warm-up, regime map) uses fit only, as in sims 1/3.

## 3. Costs

- **Primary:** `research/cell_cost.registry_cost(sym, as_of=run_on,
  share_price_usd=last close)` at the creation notional (USD 1,000) — T2's own
  oracle, the all-in round trip. Measured 2026-12-23: **49 of 1,341** cached daily
  series are registry-priced.
- **Every other series:** the **median registry round trip of the priced series of
  the same kind**, computed in the run (derived from data: the registry on
  `run_on`). Basis: the matched-imputation rule `cell_cost` already rules on
  (Novy-Marx & Velikov 2016, graded A there). Measured 2026-12-23 the priced
  medians are: US 21.2 bps (29 priced), FX 17.0 (5), CC 180.0 (2: BTC, XRP),
  NONUS 33.8 (13). FX and CC rest on few schedules; the registry-subset
  sensitivity below is the check. The
  creation loop's own `price_cell` was tried first and rejected for this run: from a
  worktree its fabric loader fails (`class_interim_loader_failed`) and its class
  interim charged crypto 11 bps, below Kraken's published fee.
- **Sensitivity (reported, not the verdict):** the registry-priced subset alone
  (≈44 series), and the whole panel at zero cost.

## 4. Arms and statistic

**Arms:** B, V, E99, E95, H1, H10, CR (simulation 1's code, unchanged:
`mc_cl1565_weighted_ensemble.arm_positions`) and RS, RSF (simulation 3's code,
unchanged: `mc_cl1565_regime_selection.positions` with `label_seq`). B is the
same family in both (best fit net Sharpe). **Trials counted: 8 arms against B.**

**Per series i and arm k:** d_ik = Sharpe_test(k) − Sharpe_test(B), annualised at
252.

**Across the panel:**
- mean, sd, and the i.i.d. se = sd/√N;
- **ρ̄_k**: the mean Pearson correlation of the daily (net_k − net_B) test streams
  over overlapping dates, for **4,000 seeded random pairs** with ≥ 250 overlapping
  dates (chosen a priori: enough pairs for ρ̄ to ±0.005);
- **design effect DE_k = 1 + (N − 1)·max(ρ̄_k, 0)** (Kish 1965), **se_adj =
  se·√DE**, **t_adj = mean / se_adj**.

## 5. The verdict, fixed, per arm

The multiplicity bar for 8 arms is **|t_adj| ≥ 2.73** (Bonferroni, two-sided 0.05/8).

| reading | rule |
|---|---|
| ADDS EDGE | t_adj ≥ 2.73 AND mean > 0 in at least 3 of the kinds that have ≥ 20 series |
| WORSE | t_adj ≤ −2.73 |
| EQUIVALENT | |t_adj| < 2.73 AND |mean| + 2·se_adj ≤ 0.10 |
| INCONCLUSIVE | anything else |

**Power stated in advance:** target MDE 0.10 Sharpe at 80% power needs
se_adj ≤ 0.10 / (2.73 + 0.84) = **0.028**. With N ≈ 1,038 and sd 0.26-0.48 the
i.i.d. se is 0.008-0.015, so the target holds while DE ≤ 3.5-12, i.e. **ρ̄ up to
~0.002-0.01**. If ρ̄ is larger the run reports INCONCLUSIVE where it must, and the
measured DE is itself the finding (the panel is less independent than its count).

**Regime arms' placebos** (sim 3's 20 label shifts) are NOT re-run on the panel
(cost); an ADDS EDGE on RS/RSF would owe them before any recommendation.

## 6. The gate: synthetic panels first (numpy, seeded)

- **KP1 null calibration:** 200 panels of 300 series x 500 test bars; per series,
  B and arm streams = common factor + idiosyncratic noise, zero mean, with the
  common share set so the pairwise diff-stream correlation is 0.05 (a priori: the
  order expected among same-kind equities). Rejection rate of |t_adj| ≥ 1.96 must
  be ≤ 0.05 + 3 binomial se (= 0.096).
- **KP2 power:** the same panels with ρ = 0.002 and a planted arm gain of 0.10
  annual Sharpe per series: detection (t_adj ≥ 2.73) rate ≥ 0.80.
- **KP3 holdout untouched:** on every real series, test end ≤ dev (counted; must be 0
  violations).
- **KP4 cost floor:** every series is charged > 0, with its source (registry or
  same-kind median) recorded.

**Plants (each RED, identical seed):** `--plant-iid-se` (DE forced to 1 → KP1 RED),
`--plant-read-holdout` (test span = [dev, n) → KP3 RED), `--plant-zero-imputed`
(unpriced series charged 0 → KP4 RED).

## 7. Break-test before running (addendum 411)

- **Reused holdout:** none read (§2). The validate spans of the five CL-18 series were
  read before; they are excluded.
- **Hindsight labels:** the labeller is the causal one (CL-171) with a one-bar delay,
  as sim 3; no new label.
- **Small N per cell:** this note exists to fix it; ρ̄ makes the effective N explicit.
- **Uncounted trials:** 8 arms counted in the bar; the cost sensitivity and the
  registry subset are reported, not voted.
- **Cost differences:** imputed costs are named per series; the registry subset is the
  check that imputation does not drive the verdict.
- **A settled ruling it re-opens:** none; no admission follows from this run alone.
- **An existing module it duplicates:** none — it imports sims 1 and 3's arm code,
  `cell_cost.registry_cost`, `holdout.boundary_for_dated` and the cache loader.

## 8. Determinism

One seed (`--seed`, fixed 20261223) for pair sampling and synthetic panels;
`--run-on` is the recorded day; no clock in any path.

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real result is read

Gate `scripts/mc_cl1565_panel.py` at 273c405a8, seed 20261223; records
`research/data/R-CL1565-5/gate_first_run_273c405a8.json` and
`research/data/R-CL1565-5/plants_first_run_273c405a8.json`.

- **GREEN.** KP1 null rejection rate 0.075 against the bar 0.096 (200 panels,
  ρ 0.05); KP2 detection 1.00 at a planted 0.10 gain (ρ 0.002); KP3 0 of 1,038
  test spans past the boundary; KP4 0 series charged zero.
- **Plants all RED:** iid-se 0.61 rejection (KP1); read-holdout 1,038 violations
  (KP3); zero-imputed 994 series charged zero (KP4).
- **Reading of KP1:** 0.075 is inside the bar but above the nominal 0.05: the Kish
  widening with an estimated ρ̄ is slightly liberal at ρ 0.05. The verdict's bar is
  |t_adj| 2.73, not 1.96, so this does not move a reading; it is named so that a
  borderline t_adj near 2.73 is read with it in mind. Not re-tuned.
- **Panel as built (derived from data, registry as of 2026-12-23):** 1,348 cached
  series, panel N 1,038 (US 666, FX 155, CC 140, NONUS 77), 44 registry-priced;
  same-kind medians US 21.2, FX 17.0, CC 180.0, NONUS 33.8 bps round trip.


## Dated note, 2026-12-23 (session A11): NO FRESH-SEED LEG yet — fresh_collapsed, and the disclosed deviation that repairs it

*Raised by amos-assistant, relaying A6's CL-1524 census (wt-A6 `research/data/R-CL1524-build/head_census.txt`); checked against this programme's scripts: each `R24["seeds"]` is `{"fixed": [20261223], "fresh": "--seed, run on the day"}`, and every run so far used the default `--seed` 20261223.* On 2026-12-23 the run-day fresh seed IS the fixed seed, so **every CL-1565 gate and real run recorded on 2026-12-23 (sims 1-4 and the panel) has no fresh leg**; none is fresh-seed evidence and none is cited as such. **Deviation, disclosed before it runs:** the fresh leg for this programme is seed **2026122399** (the run day x 100 + 99, outside every fixed seed of these gates), run on the planted/synthetic gates only — the real measurements read no random draw except ρ̄'s pair sample and sim 4's label permutation, which the fresh run of the panel statistic does not change in kind. Results are recorded below as their own block, beside the fixed-seed block, and the fixed-seed readings are not edited.


### Fresh-seed leg, seed 2026122399, run 2026-12-23 (A11) — the disclosed deviation above; records `research/data/R-CL1565-fresh/`

| gate | fixed seed 20261223 | fresh seed 2026122399 |
|---|---|---|
| sim 1 `mc_cl1565_weighted_ensemble` | NOT GREEN, K2 RED | NOT GREEN, K2 RED; K1, K3-K5 OK |
| sim 2 `mc_cl1565_learned_linear` | NOT GREEN, K1/K2 RED | NOT GREEN, K1/K2 RED; K3-K5 OK |
| sim 3 `mc_cl1565_regime_selection` | NOT GREEN, K1/K2 RED | NOT GREEN, K1/K2 RED; K3-K5 OK |
| sim 4 `mc_cl1565_meta_label` | NOT GREEN, K1 RED (ML − B −0.29, t −3.4), K2 RED | NOT GREEN, **K1 OK at the edge** (−0.098, se 0.101, t −0.97), K2 RED (−0.046, t −0.52; MRF −0.011); K3 0.053, K4, K5 OK |
| panel `mc_cl1565_panel` | GREEN, KP1 0.075 | GREEN, KP1 0.070, KP2 1.00, KP3/KP4 clean |

**Reading:** the power failures (K2 everywhere; K1 for sims 2-3) reproduce on a fresh seed, so they are properties of the techniques at this signal-to-noise, not of one draw. The one disagreement is sim 4's K1: the size of the filter's loss where the edge is unconditional is seed-dependent (−0.29 vs −0.10); its sign is not. The panel statistic's calibration reproduces.

## The real panel measurement, 2026-12-23 (A11) — read once, the verdict by the fixed rule (§5)

**fresh_collapsed:** run at seed 20261223 = the run-day fresh seed; the seed here
touches only ρ̄'s pair sample. Record `artifacts/cl1565_panel/real_2026-12-23.json`,
gate 273c405a8. **N 1,038, skipped 0**; holdout never read, no reservation written.

**Results (primary: registry cost, else same-kind median):**

| arm | mean (arm − B) | sd | ρ̄ | DE | se_adj | t_adj | reading |
|---|---|---|---|---|---|---|---|
| V | −0.096 | 1.84 | 0.006 | 7.1 | 0.153 | −0.63 | INCONCLUSIVE |
| E99 | −0.161 | 0.59 | 0.013 | 14.6 | 0.071 | −2.28 | INCONCLUSIVE |
| E95 | −0.342 | 0.70 | 0.024 | 25.4 | 0.109 | −3.13 | **WORSE** |
| H1 | −0.178 | 0.85 | 0.011 | 12.8 | 0.095 | −1.88 | INCONCLUSIVE |
| H10 | −0.230 | 0.60 | 0.019 | 20.8 | 0.085 | −2.71 | INCONCLUSIVE |
| CR | +0.194 | 0.52 | 0.115 | 120.2 | 0.176 | +1.11 | INCONCLUSIVE |
| RS | −0.051 | 0.46 | 0.001 | 1.9 | 0.019 | −2.60 | **EQUIVALENT** |
| RSF | −0.051 | 0.46 | 0.002 | 2.9 | 0.024 | −2.10 | **EQUIVALENT** |

Per kind (mean arm − B): the forgetting and Hedge arms lose most in CC (−0.52 to
−0.82) and FX (−0.38 to −0.59), and little in US/NONUS (−0.01 to −0.28). CR is
+0.26 US, +0.32 NONUS, +0.06 FX, −0.03 CC.

**Sensitivities (reported, not the verdict):**
- *zero cost:* every sim-1 arm moves to within ±0.10 of B (E95 −0.04, H10 −0.07,
  CR +0.09); RS/RSF 0.000. **The sim-1 arms' losses are their trading cost, not
  worse selection.**
- *registry-priced only (N 44, almost all US):* every arm INCONCLUSIVE; signs as
  primary except RS +0.04 and V +0.10; E95 −0.35 (t −2.6).

**Reading:**
1. **The power target was NOT met for the sim-1 arms.** ρ̄ came in at 0.006-0.115,
   not the ≤ 0.01 §5 needed, so the design effect is 7-120 and se_adj 0.07-0.18
   against the 0.028 target. The panel of 1,038 behaves like 9-150 independent
   series for these arms. **That is itself the finding §5 anticipated:** the
   estate's cached universe is far less independent than its count, chiefly
   because arms that hold the market more than B (CR, V) share its moves.
2. **Regime-conditioned selection (sim 3) is EQUIVALENT to B within ±0.10**, now
   at power: mean −0.05, interval −0.09 to −0.01. With its planted K1/K2 RED on
   both seeds, the recommendation NOT to admit this form stands, and is now
   affirmative rather than for want of power.
3. **Fast-forgetting weighting (E95) is WORSE** (−0.34, t_adj −3.1), and the
   zero-cost run says why: turnover at real cost, worst in crypto and fx.
4. **CR's +0.19 is not read as edge.** Sim 1 found CR ≈ buy-and-hold on the five
   series; ρ̄ 0.115 is the signature of a common market exposure, and the gain sits
   in US/NONUS equity over test spans in a rising market. An arm that beats B by
   holding beta is not a family-set technique; nothing is recommended on it.
5. **Sim 1's small-gain question (survey §10) stays open at the forgetting arms'
   own power** (E99 and H1 INCONCLUSIVE, point estimates −0.16 and −0.18). No
   result here suggests a gain; the remaining uncertainty is on the downside.

**Agreement:** the literature leg (gains reported only at 2-15 bps), both seeds'
planted gates, and the panel measured on this tree (derived from data: 1,038 cached
daily series, registry costs as of 2026-12-23) agree that none of the four
techniques adds edge over the best single family. They DISAGREE only on CR's sign,
explained in reading 4.

**Simulation leg:** scripts/mc_cl1565_panel.py

### Graded sources this note stands on (grade first; graded where first read, not re-read here)

| grade | source | read |
|---|---|---|
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
| A | Novy-Marx & Velikov 2016 (matched cost imputation), as graded in `adaptive_apex/research/cell_cost.py` and `research/R-F10-loop-cost-input.md` | not re-read here; the imputation rule only |
