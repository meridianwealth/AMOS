# Pre-registration — break test of R-F08-2 (GATE vs RECORD for the CL-219 cross-rule door)

Written 2026-10-14 BEFORE any simulation was run. Read-only facts gathered before writing (no results of the
simulation below):

- Judged rows with a KC4 p (data/loop_state bg_passes + bg_failures): 5,478 rows, 1,129 cells; families judged
  per cell: 1:379, 2:271, 3:196, 4:124, 5:73, 6:31, 7:28, 8:16, 9:4, 10:5, 11:1, 12:1 (mean ~2.6, median 2).
- Real pools (replay artifact): 4-8 OTHER rules seen per cell (the PLANNED set, not the judged set), own grids
  4-10, prior_looks 0 on every replayed row.
- g1 passes 0.68% of judged rows; KC4 own-grid passes 18%.
- Downstream (read in code): the T1->T2 gate (`promotion_judge.t2_promotion_gate`) has five conditions —
  parity, trade count, cost containment, cost CI, live route. **No returns test and no multiplicity control**
  (T-R11 "it does NOT re-verify edge"). The forward judge retires on stop-out or an anytime-valid
  edge-ABSENT bound (its own doc: ~0.034 of dead edges caught). Paper fills run 0-2 per strategy in 3-6 weeks.
  So nothing downstream would catch, in any useful time, a false pass that RECORD admits and GATE refuses.

## Unit and arms

Unit: one instrument CELL. Per cell, P planned rules (P-1 = the pool's other rules), each with a grid of 5
configurations; the candidate is grid member 1. A rule reaches the judge when it passes a screen on the
development window (dev t-stat of the candidate > s, s calibrated ONCE, before scoring, so the mean judged
rules per cell is within 20% of the measured 2.6). Development 750 bars, holdout 375 (design's values).

- RECORD: final = g1 AND KC4 own-grid (consistent p <= 0.05).
- GATE:   final = RECORD AND cross-rule door (candidate p over own grid + every other PLANNED rule's candidate
          <= split level). Door stands aside when the cell has no other planned rule and no prior look.
- g1 (main): the estate's own MinTRL door — `deflated_sharpe.minimum_track_record_length` at 0.95 against 0 on
  the holdout (holdout n >= MinTRL, holdout SR > 0). g1 (strict sensitivity): holdout t > 2.33.
  Other g1 doors (plateau, drawdown, cost, KC1-3) are NOT modelled; an edge-blind door scales TP and FP equally
  and leaves the ratio below unchanged; an edge-dependent one is the strict sensitivity.

KC4 and the door are computed with the vectorised arithmetic of `scripts/mc_cl219_design.py`, after a parity
check on this seed against `hansen_spa.spa_test` (KC4) and `cross_rule_door.evaluate` (door) on the same draws;
if parity fails the run is void.

## Worlds (each 2,000 cells unless stated; 199 bootstrap resamples)

Central: P ~ uniform{5..9}, rho_between 0.45, rho_within 0.85, per-rule edge probability pi = 0.05, true annual
SR of an edge rule = 1.0, Gaussian shocks.
Sensitivity grid (one factor at a time from central): pi in {0.02, 0.10, 0.25}; SR in {0.5, 1.5};
rho_between in {0.2, 0.8}; g1 strict.
Adversarial against GATE:
- A1 DRIFT: every rule on the cell shares a positive mean (instrument drift; SR 0.6 each), no rule-specific
  edge, plus pi as central for rule-specific edge.
- A2 NEAR-DUPLICATES: rho_between 0.95.
- A3 PRIOR LOOKS: 30 earlier library looks counted by the Bonferroni split (CL-11 (4)).
Adversarial against RECORD:
- B1 SEARCH-HEAVY: P = 22 (the live sweep), all null, screen as calibrated.

## Metrics

TP = edge-rule final passes, FP = null-rule final passes (in A1, a rule with only the drift mean is reported
as its own column "drift passes" — it is NOT counted as null and NOT as edge; the question of whether drift is
edge is stated, not decided here).
dFalse = FP_RECORD - FP_GATE, dTrue = TP_RECORD - TP_GATE, R = dTrue / dFalse (true edges given up per false
pass removed). PPV = TP/(TP+FP) under each arm. 95% CIs by a seeded bootstrap over cells (2,000 resamples).

R is also the break-even: GATE is the better default iff one false admission costs more than R missed edges.

## Decision rule (fixed now)

Basis for the threshold X = 1 (chosen a priori): with no downstream returns check (above), a false admission
and a missed true edge each mis-assign one candidate for a live slot; no record in the estate states an
asymmetry, so equal weight is the neutral a priori. X = 3 is reported as Harvey & Liu's direction (misses weigh
more) but does not decide.

- **REFUTED** if in the CENTRAL world the 95% CI lower bound of R exceeds 1 (GATE gives up more true edges than
  false passes it removes, at equal weight).
- **HOLDS WITH LIMIT** if central R's CI upper bound is < 1 or straddles 1, but R's CI lower bound exceeds 1 in
  any non-adversarial sensitivity world or in A1/A2/A3 — the limit is named by that world.
- **HOLDS** otherwise.

Seeds: master seed 314159 (chosen a priori, never used by the F08 sessions: 20261014, 7, 2718). A fresh seed
27182818 re-runs the central world only, as a stability read.

## Change record (after a 100-cell smoke run of the central world, before any decision-scale run)

- Cells per world raised from 2,000 to 20,000: the smoke run showed ~0.05 final passes per cell, so 2,000 cells
  would give ~20 false passes and a CI on R too wide to decide anything. The decision rule is unchanged.
- The bootstrap CI clips an infinite R (dFalse = 0 in a resample) at 1e6 so the quantiles are defined.
- Screen threshold calibrated to s = 0.5 (mean judged per cell 2.35 against the measured 2.6, within 20%).
