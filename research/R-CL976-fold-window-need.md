# R-CL976 — a fold's window need read off the development span (F176-MULTI-INSTRUMENT-LANE)

Session A3, worktree wt-A3, row CL-976 (K11 TIME-NOT-THE-DATAS, no ruling needed), 2026-11-20, base 9b6566be.
Handed by amos-assistant (vault 07b04a90, door lines 9f1417bf).

## Route

The claim (CL-976, vault `05-build/open-items.md`): "A fold's training-only re-ask reads turnover off its own test
window." Read at the code (R4 step 2, the failing thing itself), `scripts/loop_background.py` `run_cell_pipeline`,
base 9b6566be: `def _fold_select(train_dates, _pm=posmap, _ix=iidx, _need=need, ...)` then `if _need >
len(train_dates): return False, (f"infeasible window: ...")`. `need` is `window_bars_for(minimum_trades=min_trades,
trips_per_bar=trips_bar)` with `trips_bar = dev_unit.trips_per_bar`, the trade unit of `dated[:dev_n]`, the
DEVELOPMENT span, which `fold_refit.refit_reading` splits into every fold's training and test windows. The row's
release line numbers (4181-4187, 4559-4562) are the release's; at HEAD the turnover itself is already the fold's
own (F198 / CL-37, `_tu`), and only the window need still reads the development span. Answered at step 2.

## Differential

(a) **The fold's window need is the development span's.** Evidence for: the closure default `_need=need`, read
above. Separating test: a fold whose own span trades far slower than the development span; on the base it passes
the window check (plant RED, `AssertionError: assert (True is False)`).
(b) **The capture or the screen also read the development span.** Refuted by reading: `_fr.capture_per_trip` and
`_fr.screen` take `train_dates`, and `trips_per_bar=_tu.trips_per_bar` is the fold's own since CL-37.
(a) is the gap.

## Gap

Missing: a fold's window need on its own training span. Today a fold's "infeasible window" verdict compares its
training length with a need computed from turnover over the whole development span, its own test window included,
so a fold that trades too slowly on its training bars can pass, and one that trades fast enough can be refused.
What the build does that the check does not require: it reorders the fold's checks so a span with no completed
round trip is refused before any need is computed (a need from zero turnover is undefined), and it keeps the same
minimum trades (`min_trades_for(family)`) as the pipeline's own window test, so the two windows differ only in the
span they read.

## Classification

Eng, no ruling. One closure inside `run_cell_pipeline`; no new number (the same `window_bars_for` and minimum
trades); no money, order, universe, compliance, amendment or external send.

## Pre-mortem

1. A fold span with completed trips but a need larger than the whole development span: refused as infeasible, as
   the pipeline's own window would. Correct.
2. A message change: a span with no completed round trip now reads "no completed round trip" before
   "infeasible window"; any reader that counts by message sees the first more often. Stated.
3. The plant is a source extraction; if `_fold_select` is renamed or moved out of `run_cell_pipeline`, the test
   raises on its own assertion, by name, not silently.

## Measured

Derived from data: `data/loop_state/bg_failures.jsonl` on the live tree, read 2026-11-20: 38 rows refused a fold
selection with "infeasible window: N bars needed, M in the training span", run_on 2026-11-18 to 2026-11-20 (the
release's code, which reads the whole series). So the window check decides real folds every day; which of those 38
would flip under the fold's own need is not re-run here (it needs each cell's positions).

## Graded sources

| Grade | Source | Bearing |
|---|---|---|
| A | Lopez de Prado (2018), *Advances in Financial Machine Learning*, ch. 7, purged cross-validation, as already relied on by `fold_refit` (CL-697, research/R-CL697-sample-size-and-basket.md) | a fold's training statistics must not read its test window; this note adds no new source |

## Reconciliation

Code: CL-37 moved the fold's turnover to its own span and left the window need on the development span. Vault:
CL-976 names the leak on the release's line numbers. Research: purged CV forbids any training statistic from the test
window. They agree; the register's line numbers are the release's, which reads the whole series, so the release leaks
more than HEAD, and this build closes the part HEAD still had.

## Simulation

**Simulation leg (planted run):** tests/test_cl976_fold_window_need.py

No figure or threshold moves; the plant and twin are the run.

**Agreement:** the code (the closure default), the record (38 window refusals in three days) and the research
(purged CV) agree that a fold's window need must be its own training span's; they disagree only on where the leak
sits (the release's whole series against HEAD's development span), which is a release lag, not a second defect.
