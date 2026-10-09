# R-F40 — the cross-asset estimator's logistic scales (CL-137)

*Cluster `F40-CROSS-ASSET-SCALES`, fault CL-137, session `-86`, 2026-10-08.
Built: `adaptive_apex/runtime/cross_asset_regime.py` CROSS-2,
`scripts/cross_asset_loop.py` (version keying). Gate:
`scripts/mc_f40_cross_asset_scales.py`. Tests:
`tests/test_f40_cross_asset_scales.py`.*

## 1. The gap (R3), named before the build

`_distribute` passed each input through `_soft(value, threshold, scale=k)`
with four absolute constants — 0.25 VIX points, 0.06, 0.30, 0.25 — and
commit `79444a6`, which introduced them, states a basis for its other
constants and **none for these** (R1 blank). What the system did in their
absence: the call's confidence was set by whether VIX crossed 19.3, and two
of the four inputs could neither raise nor lower it much.

## 2. Station 1 — the row re-measured

Every figure in CL-137 HELD on the live `PANEL-I1` panel (3,957 rows through
2026-10-06, fit pinned to 2020-05-13, held out 1,602 rows): share of held-out
days inside each term's 5%–95% band — vix 10.3%, term 85.4%, rho 100.0%,
participation 100.0%.

What the row did not state, **measured** on the fit span (2,355 rows): the
scale as a fraction of each column's own standard deviation is **0.035 (VIX),
0.74 (term), 1.44 (rho), 1.38 (participation)** — a 41x spread in sharpness
across four inputs that the model combines as if comparable.

R4 step 4, who consumes the value: the call's MARGIN is a pre-registered
covariate of the decay monitor (`runtime/regime_exit.py` `COVARIATES`), which
predicts whether the declared state ends within five bars. Nothing acts on a
call: R-EST-9 is pending and `runtime/pipeline.py` does not import this
module. The blast radius is the call log, its scorer, the F33 gate's recorded
table and the tests.

R4 step 6, the ledger: no ruling governs the scales (none was ever stated), so
none is re-opened. R-VOC-4 (the vocabulary), R-EST-5 (the 250-row floor) and
F33's pinned fit span are untouched.

## 3. Graded sources

| Grade | Source | Finding | Bears on the fix |
|---|---|---|---|
| A | van Dijk, Teräsvirta & Franses, *Smooth transition autoregressive models — a survey of recent developments*, EI2000-23/A §5.2 p.24 (the working-paper version of Econometric Reviews 21(1) 2002; published wording not read) | dividing the transition by "the sample standard deviation of s_t, makes gamma approximately scale-free"; "If the transition function remains almost constant in the whole sample ... the estimation fails" | **FOR** tying each scale to its input's dispersion; names the near-constant transition (our rho and participation terms) as a failure. **Limit:** there gamma is then ESTIMATED per transition; this is the grid's scale, not a rule for a shared a-priori value |
| A | same, pp.24–25 | for large gamma "the transition function comes close to a step function"; "high accuracy in estimating gamma is not necessary" | Confirms the VIX term (standardized gamma ~29) is effectively a step; also says the exact width matters little — consistent with what the bootstrap below found |
| A | van Dijk (1999) thesis, eq. 3.26 p.79 | standardizes by the SD "to make γ scale-free"; the fitted standardized γ is 200, no standard error | **AGAINST** assuming standardization yields a smooth transition: the soft form's purpose here (confidence not maximal at a crossing) is this model's own a-priori choice, stated as such |
| A | Rousseeuw & Croux 1993, JASA 88:1273 | MAD: "50% breakdown point" but "low (37%) Gaussian efficiency" and "aimed at symmetric distributions"; "Q_n attains 82%", no location estimate needed; IQR breakdown 25% | **FOR Qn** over the SD and the MAD: VIX and the variance ratio are right-skewed |
| B | Holló, Kremer & Lo Duca 2012, ECB WP 1426 (the CISS) §3.3 — not peer-reviewed; the ECB publishes the index the paper describes | standardisation "implicitly assumes variables to be normally distributed ... (e.g., in the case of variances) ... sensitive to aberrant observations", and SDs over expanding samples "can be subject to large revisions"; proposes the empirical CDF | Shapes: against the SD, and a CDF transform was tried as candidate D (§5). Its §4.1 reclassification warning is why the scales are frozen with the fit |
| B | Whaley, *Understanding VIX* (J. Portfolio Mgmt 2009; SSRN 1296743 read) — the designer of the original VIX | VIX has an absolute economic reading ("if VIX is at 60 ... 11.5% over the next 30 days") and "frequently spikes upward" | **The opposing source.** Argues VIX's units mean something; answered in §6. Its spikes argue for a robust scale |
| A | Preis et al. 2012, Sci. Rep. 2 (from `research/R-F33-cross-asset-panel.md`) | average correlation rises with market stress, measured over WINDOWS | Bears on the sibling in §7, not on the scales |

Teräsvirta 1994 (JASA) is CITED AND NOT QUOTED: no free copy was found; it
shapes nothing. No source was found for the familiar "VIX 20/30" regime
levels, so they shape nothing.

## 4. Reconciling code, vault and research

* **Code vs its own docstring.** `_soft` says the form is soft so a crossing
  bar is not maximally confident; the constants made VIX a step. The
  sibling single-asset estimator scales RELATIVELY (`(vol - thr) / thr`,
  slope 4) — the estate's own precedent was dimension-free, and this module
  departed from it without a reason. A contradiction between two owners IS
  the finding (R4 (a)).
* **Vault.** The regime note records the CSV model's dislocation share as
  "unvalidated"; nothing there rules the scales. F33's addendum 638 logged
  CL-137 and declared its fix "its own act with a before-and-after".
* **Research.** Unanimous that a transition's slope must be read in its
  input's dispersion; divided on whether it is then estimated (it is, in
  STAR) or fixed. Here there is no dependent variable to estimate it
  against, so it is fixed a priori — and §5 measures how much that matters.

## 5. Measured — five candidates on our own panel, then broken

All **measured** on `PANEL-I1` with the loop's pinned fit; scripts in the
session scratchpad, results in the gate's `real_data_record`.

| Candidate | Fit-span margin AUC (call ends within 5) | Held-out AUC | Held-out in-band vix / term / rho / part |
|---|---|---|---|
| CROSS-1 constants | 0.658 | **0.562** | 10.1 / 85.4 / 100 / 100% |
| SD x1 | 0.705 | 0.761 | 86 / 29 / 35 / 70% |
| MAD x1 | 0.675 | 0.706 | 51 / 25 / 25 / 63% |
| **Qn x1 (adopted)** | 0.674 | 0.698 | 53 / 25 / 21 / 63% |
| empirical-CDF (CISS-style) | 0.789 | 0.730 | 37 / 17 / 20 / 28% |

**Block bootstrap** (20-day blocks, 1,000 reps, seed 20261008), CROSS-2 at
widths 0.5–3 against CROSS-1: on the held-out span every width beats CROSS-1
by **+0.13 to +0.21 AUC with 0 of 1,000 reps at or below zero**; on the fit
span the gain is positive but its 90% interval straddles zero for widths
<= 1.5. So the defect's fix is robustly better; the width is weakly
identified.

**What broke, and what was dropped:**

* **The SD** — 2% of fit rows planted as spikes moved it +43% to +220%; Qn
  +4% to +6%, MAD +2% to +6%. A crash entering a refit would soften VIX
  threefold. Dropped.
* **The empirical CDF** — best on the fit span, not on held-out; ordinal, so
  every value past the fit span's maximum reads the same; and it moves the
  threshold coordinate as well as the scale, which is a larger change than
  the gap. Not adopted; it remains the strongest alternative (§8).
* **Tuning the width to the AUC** — the AUC rises monotonically in width on
  both spans with no interior optimum in the grid, so a fit-span selection
  picks the grid's edge. At width 3 every term sits in its band on 95–99% of
  held-out days: CL-137's other half (terms that never saturate) returns for
  all four. Width 1 was set in the module **before** the bootstrap ran and is
  kept, a priori.
* **My own gate's first I2** ("in band on 10–90% of days") was FALSE: the
  shipped path failed it in 5 of 18 simulated worlds, because how many days
  sit near a threshold is a property of the data's shape. Restated as what
  the mechanism claims (§6).

**The checks before adopting:**

| Check | Finding |
|---|---|
| Reused holdout | The held-out span was read for 22 candidate readings (16 + 6). None chose anything: width and estimator were fixed by principle and by the fit span; held-out only confirms "beats CROSS-1", where the margin is large. Recorded so it is visible |
| Hindsight labels | The AUC's target is the model's own later calls, not a hand label; the named-event table is inspection, used in no fit |
| Small N per cell | 2,100 fit rows and 1,597 held-out pairs, with block resampling for autocorrelation |
| Uncounted trials | 22 held-out readings, counted above; no verdict or trade depends on them |
| Cost differences | None: no order path reads a cross-asset call |
| A settled ruling it re-opens | None governs the scales; F33's pinned span and R-VOC-4's vocabulary are kept |
| An existing module it duplicates | None: `capability_inventory --check logistic / calibrat` names no scale estimator; Qn is new to the estate |

## 6. Simulated — `scripts/mc_f40_cross_asset_scales.py`

18 simulated worlds (seeds 7, 11 and sha256 of the run day; six each), a
latent three-state Markov chain emitting the four inputs in their real units.
GREEN: **108 of 108 plant runs RED, 0 healthy-invariant failures,
byte-identical on re-run.** Graded: I1 unit invariance for the three
quantile-thresholded inputs (CROSS-1 fails it — a re-unit of VIX changes its
calls); I2 one width in dispersion units across all four, and no step; I3
spike robustness (the SD plant fails); I4 pinned to the fit span (a
whole-panel plant fails); I5 the loop never skips or pools across versions;
I6 a set with no scales is refused.

**Whaley's objection, answered by I1's scope.** The threshold's LOCATION can
carry economic meaning, and `term_inversion` at 1.0 does — which is exactly
why I1 does not claim invariance for `term_ratio`. The WIDTH is a statement
about how far past a threshold a value must sit before the model is sure,
and that is a statement about the input's variability, not its units.

## 7. Sibling found by the build — the same-day `rho_proxy`

With the `together` term no longer flat, the input's own noise shows:
`rho_proxy` has lag-1 autocorrelation **0.12** on held-out, against 0.90–0.99
for the other three, and reads 0.79 / 0.10 / 0.44 / 0.76 on four consecutive
tariff-shock days (2025-04-04 to 04-09). Under CROSS-2, flips into or out of
DISLOCATION rise 20 -> 42 and total flips 156 -> 168; one-day blips are
unchanged (56 -> 57). This is the input's noise, previously hidden by a term
too flat to carry signal or noise. A same-day variance ratio is a
one-observation correlation estimate; Preis et al. measure over windows.
Smoothing it changes the panel's definition, a different mechanism with its
own research — **logged through the door, not fixed here.**

## 8. Pre-registered, not adopted (E)

* A shared width against one per input, estimated on a disjoint span —
  STAR estimates per transition; equal sharpness is not equal informativeness.
* The empirical-CDF coordinate against Qn, on the forward record.
* Width 1 against 2, on the forward record: the loop now scores each estimator
  version apart, so the forward calls will say.

**Agreement:** the three legs agree that CROSS-1's scales were wrong and that
each must be read in its input's own dispersion — the A literature on
standardizing the transition, the measurement (41x spread; CROSS-1 worst on
both spans, decisively on held-out), and the simulation (CROSS-1 fails unit
invariance; SD fails spike robustness). They DISAGREE on the width: the
literature estimates it, the measurement cannot identify it (monotone AUC, CIs
straddling zero on the fit span), and the simulation says nothing about it. So
the width is a stated a-priori choice, pre-registered for the forward record,
and the CDF transform is the strongest unadopted alternative.
