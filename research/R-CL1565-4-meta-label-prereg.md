# R-CL1565-4 — Step 1: pre-registration of simulation 4, a meta-labelling trade filter on the best single family, on the CL-1565 panel

**Four-step: step 1 of 4**

*Session A11, worktree wt-A11, 2026-12-23. Row CL-1565 (F04-SHAPE-MAP-COVERAGE).
Survey `research/R-CL1565-algo-ml-family-set-survey.md` §6 item 4 and §10 (power).
RESEARCH ONLY: committed BEFORE the gate `scripts/mc_cl1565_meta_label.py` is
written, and before the panel re-run of sims 1 and 3 (`R-CL1565-5`) has returned
a result. Nothing is admitted and the judge is unchanged.*

## 0. The question and why

At 80 bps a side, a gain — if there is one — comes from trades NOT taken. The
survey's only usable evidence is a synthetic design (OpenQuant runbook, C/E):
meta-labelling captured about a sixth of the oracle gain and did not rescue a
no-edge rule (S4); the practitioner source (Hudson & Thames, B, sells MlFinLab)
reports precision gains with no costs and no net Sharpe (S3). **Falsifiable
expectation:** a small positive gain on series where B has edge, zero where it
has none, judged on net Sharpe, never on F1.

## 1. Objects

- **Panel, spans, costs, families:** exactly `R-CL1565-5` §1-§3 (1,038 series as
  built at 273c405a8; fit = first 2/3 of development, test = last 1/3; holdout
  never read, no reservation; registry cost else same-kind registered median).
- **Primary B:** the family with the best fit net Sharpe (as sims 1-3).
- **Episode:** a maximal run of bars with B's position 1, entered at bar e, last
  held at bar x. Its net = Σ ret[e+1..x+1] − round-trip cost. **Label** = 1 if net
  > 0. The label is known at the close of bar x+1.
- **Features at entry bar e** (information through bar e, the same timing as B's
  own decision): every family's position at e; sim 2's five vol-scaled lagged
  returns (`mc_cl1565_learned_linear.features`); log of the 60-bar realised sd.

## 2. Arms (chosen a priori, all counted)

- **B** — the primary, unfiltered.
- **ML** — logistic regression, L2, C = 1.0, standardised features (a priori:
  sim 2 found the sparse L1 variants lose; the least-tuned default).
- **MRF** — random forest, 100 trees, depth 3, min leaf 20 (sim 2's comparator,
  leaf lowered because episodes are fewer than bars).
- **MP (no-edge control)** — ML trained on the SAME episodes with labels
  permuted (seeded). It filters at a similar rate with no information. ML must
  beat MP for the filter to be informative, and beat B for it to be useful.
- **Mechanics:** walk-forward from the fit end, refit every 250 bars on an
  expanding window, **training only on episodes whose label is known by bar s−1**
  (the purge: an episode still open, or closing at s, is excluded). At an entry
  e the latest model decides take (p > 0.5) or skip; a skipped episode holds 0.
  Fewer than 30 known episodes, or one class only: take every bet (arm = B).
  0.5, 30 and 250 chosen a priori (250 = sim 2's refit).

## 3. Statistic and verdict

As `R-CL1565-5` §4-§5 (d_i = Sharpe_test(arm) − Sharpe_test(B); Kish design
effect from measured ρ̄; per-kind means), with two changes:
- **the bar is |t_adj| ≥ 2.81**: Bonferroni two-sided 0.05 over the panel
  programme's 10 arms (8 in R-CL1565-5, ML and MRF here; MP is a control, not a
  trial);
- **ADDS EDGE additionally needs ML (or MRF) − MP ≥ 2.81 se_adj** — the filter
  must carry information, not only cut exposure.

**Power target (survey §10):** MDE 0.10 Sharpe at 80% power ⇒ se_adj ≤
0.10 / (2.81 + 0.84) = **0.027**. N = 1,038; whether the target is met depends on
the measured ρ̄, and the run reports it. Where it is not met the reading can only
be WORSE, ADDS EDGE or INCONCLUSIVE, never EQUIVALENT.

## 4. The gate: planted worlds first (seeded)

Worlds of 3,000 bars, sim 1's latent family generator (22 families, long-only),
sim 3's two-state volatility blocks (mean block 120):
- **C-world (conditional edge):** family 0 earns in calm (drive = latent) and
  loses at 0.3 of that in volatile (drive = −0.3 x latent).
- **P-world:** family 0 earns in both states.
- **N-world:** no edge.

Invariants (paired over worlds, 2.5 bps, as sims 1-3):
- **K1** P-worlds: ML not worse than B by ≥ 1 paired se.
- **K2** C-worlds: ML beats B with paired t ≥ 2 (the design's reason to exist).
- **K3** N-worlds: rejection rate of a one-sided t ≥ 1.645 of (ML − B) per world's
  test span ≤ 0.05 + 3 binomial se.
- **K4** causality: replacing every return after t0 leaves ML's positions
  through t0 unchanged.
- **K5** charge identity: net = gross − (c/2)·Σ|Δp|, to 1e-12.

World counts: 30 C, 30 P, 150 N. **Plants (each RED):** `--plant-lookahead-labels`
(train on episodes whose label is not yet known → K4 RED), `--plant-cost-free`
(the filtered arm charged nothing → K5 RED), `--plant-label-free` (the label
ignores cost → reported; expected to raise ML's turnover, not gated).

## 5. Break-test before running (addendum 411)

- **Reused holdout:** none read (R-CL1565-5 §2).
- **Hindsight labels:** the purge in §2; K4 and the lookahead plant test it.
- **Small N per cell:** a series with < 30 known episodes falls back to B and is
  counted as a zero difference — named in the record, never dropped.
- **Uncounted trials:** ML and MRF counted in the 2.81 bar; MP is a control.
- **Cost differences:** labels are net of the series' cost; a filter that only
  cuts turnover shows as ML ≈ MP > B, which the MP condition separates.
- **A settled ruling it re-opens:** none.
- **An existing module it duplicates:** none (`capability_inventory --check
  meta_label`: no module, survey §2); it imports sims 1-3's helpers and R-CL1565-5's
  panel, statistic and seams.

## 6. Determinism

One seed (20261223) for worlds, permutation and pairs; `--run-on` recorded; no
clock in any path.

## The gate's first run, 2026-12-23 (A11) — recorded BEFORE any real series is read

Gate at 4150310a9 crashed before writing output (MRF `random_state` overflow at
world seeds ≥ 2^32); fixed at 48b748e2e, no figure or arm changed, nothing read.
Records: `research/data/R-CL1565-4/planted_first_run_48b748e2e.json`,
`research/data/R-CL1565-4/plants_first_run_48b748e2e.json`.

- **NOT GREEN.** K1 **RED**: in P-worlds ML − B = −0.29 (se 0.085, t −3.4): the
  filter skips good bets when the edge is unconditional. K2 **RED**: in C-worlds,
  built for the filter, ML − B = −0.05 (t −0.68); MRF +0.06 (t 0.99); the no-edge
  control MP −0.12 (t −1.5). K3 OK (null one-sided rejection 0.033 ≤ 0.103), K4 OK
  (0 arms moved), K5 OK (gap 3e-16).
- **Plants:** lookahead-labels RED (9 arm-world positions moved, K4); cost-free RED
  (gap 0.039, K5); label-free (not gated) C-world ML 0.12 vs B 0.02.
- **Reading:** the same pattern as sims 2 and 3: at this signal-to-noise, with
  about 100-200 episodes per fit, a learned filter cannot recover a planted
  conditional edge and pays for its errors where there is no condition to learn.
  MRF − MP ≈ +0.18 in C-worlds says the trees learn something; it does not reach
  B. Consistent with the survey's synthetic E source (≈1/6 of the oracle gain).
  **Not re-tuned.** The real panel run goes ahead as pre-registered, and its
  reading is weighed against this RED.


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

## The real panel measurement, 2026-12-23 (A11) — read once, the verdict by the fixed rule (§3)

**fresh_collapsed:** seed 20261223 = the run-day fresh seed; here it sets ρ̄'s pair
sample and MP's permutation. Record `artifacts/cl1565_sim4/real_2026-12-23.json`,
gate 48b748e2e. **N 1,038, skipped 0**; development span only.

| arm | mean (arm − B) | sd | ρ̄ | DE | se_adj | t_adj | reading |
|---|---|---|---|---|---|---|---|
| ML | −0.032 | 0.26 | 0.023 | 25.3 | 0.040 | −0.81 | INCONCLUSIVE |
| MRF | −0.025 | 0.23 | 0.035 | 37.0 | 0.043 | −0.58 | INCONCLUSIVE |
| MP (control) | −0.036 | 0.25 | 0.019 | 20.8 | 0.035 | −1.02 | — |

- **Against the no-edge control:** ML − MP +0.004 (se_adj 0.046, t 0.08); MRF − MP
  +0.011 (t 0.23). **The filter carries no information beyond skipping at random.**
- Take shares of test-span episodes: ML 0.63, MRF 0.78, MP 0.66; median 25 test
  episodes per series. Per kind every mean is within ±0.08 of B.

**Reading:** INCONCLUSIVE by the rule — the intervals (ML −0.11 to +0.05, MRF
−0.11 to +0.06) only just exceed the ±0.10 margin, because ρ̄ 0.02-0.035 widens
se_adj to 0.04, above the 0.027 target. The decisive comparison is the control:
a meta-labelling filter on B's episodes is indistinguishable from a coin that
skips a third of B's bets. With the planted K2 RED on both seeds (it could not
find a conditional edge built for it), **recommend NOT admitting meta-labelling
in this form**; the survey's expectation (a sixth of the oracle gain, no rescue of
a no-edge rule) is not contradicted, and the gain, if any, is below what 1,038
correlated series can see.

**Simulation leg:** scripts/mc_cl1565_meta_label.py

**Agreement:** the literature leg (one B with no costs, one synthetic C/E), both
seeds' planted gates and the panel measured on this tree (derived from data: 1,038
cached daily series, registry costs as of 2026-12-23) agree that the filter adds no
edge; the one disagreement is sim 4's K1 size across seeds, named in the fresh-seed
block.

### Graded sources this note stands on (grade first; each read in full, survey leg of 2026-12-23)

| grade | source | read |
|---|---|---|
| B | Singh & Joubert, Hudson & Thames blog (sells MlFinLab, ArbitrageLab, PortfolioLab, courses) | full text, survey §4.4 S3 |
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106, doi 10.1016/j.jfineco.2012.06.001 | full text, survey §4.1 and §4.5 |
