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
