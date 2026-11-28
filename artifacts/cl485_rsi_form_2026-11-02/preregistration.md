# CL-485 — Wilder versus Cutler RSI: pre-registration (session adaptive-apex-oneclick-prod-c5, 2026-11-02)

Written and hashed BEFORE any return of either form was computed. Research only:
no claim, no repo change; everything lives in this scratchpad folder.

## Question
Is either RSI form BETTER beyond noise as the decision input of the two RSI
families, or are they two indicators with different trade timing, neither
dominating?

## Cells (fixed before the run)
- rsi_reversion: every instrument with a DAILY (`1d`) rsi_reversion judged row
  in `data/loop_state/bg_failures.jsonl` or `bg_passes.jsonl`, whose daily
  cache holds at least 1,000 development bars; all 9 configurations of
  `GRIDS["rsi_reversion"]` (n in 7/14/21 x bands 20-80, 30-70, 35-65).
- rsi2_trend: the EQUITY members of that same instrument set (its ruled scope,
  R-CL473-3); all 4 configurations of `GRIDS["rsi2_trend"]`.

## Arms
- CUTLER: rsi_reversion = the shipped `r_rsi` unchanged; rsi2_trend = the
  shipped `r_rsi2_trend` with `_wilder_rsi` replaced by a simple n-bar mean.
- WILDER: rsi_reversion = `r_rsi`'s exact entry/exit logic with Wilder's
  smoothed RSI (precomputed by recursion from the series start, verified equal
  to the shipped `_wilder_rsi` on sampled bars, tolerance 1e-9); rsi2_trend =
  the shipped `r_rsi2_trend` unchanged.
- Both arms run through the shipped `single_returns` (the library backtest,
  next-close convention, cost on the turn), one instrument per cell.

## Development window only
The series is cut at `holdout.boundary_for_dated(series, fraction=0.25)` (the
loops' own arithmetic) BEFORE any rule sees it: no bar at or past the boundary
is ever loaded into a rule. No holdout is read.

## Cost (R1: chosen a priori, equal in both arms)
Round trip charged on each turn: equity 20 bps, fx 5 bps, crypto 50 bps, any
other class 20 bps. Gross (zero cost) is reported beside it. Cost differences
between the forms arise only from their turnover, which is the point.

## Statistics
Per cell and arm: annualised Sharpe (sqrt 252) of the dev daily net returns,
its t-statistic, trade count, mean hold, and the share of decision bars where
the two arms' positions differ.

Per family and per configuration: an equal-weight portfolio by DATE over the
family's instruments (each contributes on its own dev dates) for each arm; the
annualised Sharpe difference D = SR(WILDER) - SR(CUTLER) with a 95% interval
from a moving-block bootstrap over dates (block 21 days, 2,000 resamples,
seeds 20261102 and 41, both reported). The FAMILY reading pools every
configuration equal-weight into one portfolio per arm.

Pass proxy (descriptive): a cell passes when its dev net Sharpe t >= 1.96 AND
it completes >= 30 trades. Pass counts per arm with McNemar's exact test on the
discordant cells, reported, never decisive (cells are correlated).

## Materiality rule (decides)
A form is BETTER for a family only if ALL hold, on BOTH seeds:
1. the family-level net D has a 95% interval excluding zero;
2. |D| >= 0.10 annualised (a smaller difference is immaterial at our sizes);
3. at least 2/3 of that family's configurations show D of the same sign.
Otherwise: NEITHER DOMINATES. Ties do not go to either arm on the data; the
data are then silent and the choice rests on the record (the docstring's own
claim, the published definition) and on cost, stated as such.

## Honest limits stated in advance
- The pass proxy is not the judge's eight doors, the SPA door or the holdout.
- One fixed cost per class, not the registry's per-instrument charge.
- The 25% cut is the loops' arithmetic; a cell's own reservation could differ.
- Instruments were selected because the family was judged on them: the same
  set in both arms, so a comparison, not an estimate of the family's edge.
