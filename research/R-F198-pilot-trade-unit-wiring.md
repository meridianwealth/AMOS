# R-F198 — wiring the pilot's trade unit into the loop (CL-37, CL-38, CL-786)

*Session A1, worktree wt-A1, 2026-11-19. Cluster F198-PILOT-TRADE-UNIT-WIRING,
dispatched from batch B-7 (Hussain, 2026-11-19: "yes"). The mechanism was built
by L01 (`research/R-CL37-38-pilot-trade-unit.md`, addendum 580). That note's
graded sources, its simulation `scripts/mc_pilot_trade_unit.py` and its
measurement `scripts/measure_pilot_trade_unit.py` stand, and are not repeated
here. This note covers what L01 left as "Named": the WIRING.*

## Route (R4)

**The claim.** `scripts/loop_background.py` sizes the pilot in FLIPS and never
hands the pilot its positions. The quote, `run_cell_pipeline` at 58937951:

    trips_bar = (flips / len(posmap)) if posmap else 0.0
    trips_bar = trips_bar or TURNOVER.get(family, 0.02)
    ...
    trips_yr = trips_bar / 2 * bpy
    ...
    pilot = run_pilot(POOL, strategy=strategy, in_sample_returns=..., trips_per_bar=trips, ...)

The pilot's own docstring is in `adaptive_apex/research/pilot_test.py`,
`window_bars_for`: *"`trips_per_bar` is the family's measured turnover on this
bar size, **in COMPLETED ROUND TRIPS per bar**"*. Under `run_pilot`: *"A caller
that supplies none gets the return-runs approximation"*.

The route stopped at **step 2, the failing thing's OWN docstring**, which names
the unit and the caller's error. **Step 4, who consumes the value**, added
three consumers that L01 did not list:

- `fold_refit.capture_per_trip`, which holds the second `/ 2` (*"`trips = max(trips_per_bar * max(len(dates), 1) / 2, 1e-9)`"*);
- `_fold_select`, which hands each fold `_tb=trips_bar`;
- `delay_sweep.curve`, which divides the JUDGE's `trips` by 2 again (*"`trips = max(trips_per_bar * len(use) / 2, 1e-9)`"*). The judge's `trips` is the pilot's `completed_trades / window_bars`, which is already a round-trip rate. So the delay curve's standard errors stand on half the trips.

R4 (a) also found a contradiction between two owners. `_fold_select`'s own
comment says the selection is *"re-asked on a walk-forward fold's TRAINING
dates only"*, but its turnover `_tb` is `flips / len(posmap)` over the WHOLE
series, holdout included. The development-time gates (the window, the toll
gate, the cap) read turnover measured partly on holdout bars.

CL-786's claim is answered at **step 5, the store**. The last row of
`data/loop_state/bg_failures.jsonl` (6,826 rows) has no flips field and no
round-trip field. The pilot's pool row says *"trades counted from return runs
(approximation)"* and gives no flips.

## Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1. Unit only: flips handed where round trips are meant | measured flips/bar ÷ completed/bar = **2.00** median (p05 2.00, p95 2.04) over 237 cells | — | **holds** |
| G2. The two `/ 2` are bugs in their own right | — | `single_returns` charges `cost / 2` per change, so with flips in the denominator `/ 2` gives cost-bearing round trips. It was a correct LOCAL conversion: dropping it once the unit is fixed moves 1 toll verdict of 237 (capture ratio median 1.008) | **rejected as a separate defect**; it goes with G1 |
| G3. Span: turnover measured over dev plus holdout | dev ÷ whole-series completed rate median 0.997, but p05 **0.59** and p95 1.16 | the median is unmoved, so the effect is in the tails only | **holds, small**. It is the same line, and L01's simulation sized from `pos[:dev_n]` (`scripts/mc_pilot_trade_unit.py` L324), so dev-span WAS the designed wiring |
| G4. The TURNOVER fallback mixes units | fires on 43 of 280 cells (zero flips) | all 43 stop at the toll gate or as infeasible TODAY; none reaches the pilot | **holds as a unit hazard**, with no verdict at stake today |
| G5. CL-786 is a health-side gap (no check reads it) | no `count` relation over flips exists in `adaptive_apex/health/` | addendum 545 §2 item 2 names the creation loop as the WRITER, and the check as the health track's once written | the loop's half is this build |

## Gap

Missing: one trade unit across the cell pipeline. Today the window is sized
from flips over the whole series. The pilot counts net-return runs. The toll
gate and the cap convert flips locally with `/ 2`. The fold selector reuses
whole-series turnover on training dates. The delay sweep halves a rate that is
already in round trips. Neither the judged row nor the pilot row stores the
count in both units.

What the system does in its absence:
- The pilot window holds about half the trades the pilot then demands. On the 280 cells, 126 pilots are reached today and 97 are killed on the count. 81 of those kills become continues when the unit is right.
- The pilot's counter is 0.73x to 2.15x off (L01).
- The K08 "over-counted series" class cannot be seen by any check, because the `flips ≈ 2 × trips` relation has nothing to read (CL-786).

## Classification

Against the delegation interval:
- money, venue order, universe, compliance: **no**;
- a §51 or §46.3 amendment: **no**;
- an append-only rewrite: **no**;
- an external send: **no**.

A NEW NUMBER in a decision path: **no**. No threshold moves:
- `MIN_TRADES = 30` and its provenance stand;
- the toll multiple stands (`config/hunt_config.yaml`, 1.0);
- the cap stands (null).

The TURNOVER fallback is REMOVED from the cell path, not replaced by a number.
A cell with no completed round trip in its development span is refused ex
ante, the same route as an infeasible window. `window_bars_for`'s own
docstring already says that zero turnover is *"cannot-test here"*. The spawn
comes after the toll gate, so no registered trial disappears: the 43 cells all
stop before the spawn today. L01 recorded *"Rulings: none"* for the unit
correction (R-CL37-38 §6), and that stands (R2: not re-asked). **Engineering;
no ruling.**

## Pre-mortem

Assume this fix has failed a month from now. Why?

1. **Alignment.** The positions handed to `run_pilot` are off by one bar against the returns, so every count is shifted. Guard: a plant comparing the pilot's count with an independent count on a hand-built sequence.
2. **Fewer pilots and more infeasible cells read as a regression.** The 20 cells newly infeasible ex ante look like lost candidates. Guard: the addendum states the 20 with the transition table; they are the honest consequence (L01 §3, Moskowitz-Ooi-Pedersen).
3. **A downstream consumer still assumes flips.** Guard: every consumer is grepped. The out-of-cluster callers of `lb.TURNOVER` and the data gate's `min(TURNOVER.values())` (`prepare_instrument`, record only) are LEFTOVERS, named.
4. **Reversal or scaled positions.** `single_returns` earns the LONG return on any non-zero position and charges `cost / 2` on any change, size changes included. `round_trips` reads sign only. A scaled family (martingale_dca) has flips ≫ 2 × completed, which is exactly what K08's relation is meant to SEE. Recording both units, not converting one into the other, is the safe choice.
5. **The F19 refactor or A7's CL-96 change collides with `run_cell_pipeline`.** Guard: A7 lands first and this build rebases onto it; the F19 hold is relayed by amos-assistant.

## Research, graded

| Grade | Source | Contribution |
|---|---|---|
| A | Lo, *The Statistics of Sharpe Ratios*, FAJ 2002 (read for L01) | precision lives in observations, so the 30-trade floor is a TURNOVER floor; it must be counted in the unit it is stated in |
| A (definition) | NFA glossary, "round turn" (via L01) | a trade completes when the position is closed out; the position sequence implements this and the return stream cannot |
| A (contrary) | Moskowitz, Ooi & Pedersen, *Time Series Momentum*, JFE 2012 | slow rules legitimately complete few trips. A window in the right unit is longer, and more cells are honestly INFEASIBLE, never rescued by a half window |
| B | Tomasini & Jaekle, *Trading Systems* 2009 (selling the book) | the "30 trades" floor is stated in TRADES, so it is counted in trades |
| B (contrary on G3) | Bailey, Borwein, López de Prado & Zhu, *Pseudo-mathematics and financial charlatanism*, Notices AMS 2014 | any holdout information reaching a selection inflates it, so a dev-time gate must read dev-time inputs only. Argues for the span change, against the view that "turnover is not a return, so it cannot leak" |

## Reconciliation

- **Code** (what runs): flips everywhere, two local `/ 2`, no positions to the pilot.
- **Vault** (what was ruled or intended): the register rows say "unit correction, no threshold moves", and L01 built the mechanism.
- **Research**: completed round trips, counted in the unit the floor is stated in.

The code disagrees with both because of an **unbuilt intent**. L01 built the
mechanism and named the wiring for "the creation track's step (file in
flight)". The vault and the research agree.

The one place the research goes further than the vault is G3. L01's own
simulation already sized from the development span, so this too is an unbuilt
intent and not a new decision.

## Own measurement

Measured on this tree with `research/measure_f198_wiring.py` over the live
cache: 10 instruments × 28 families = 280 cells, artifact
`artifacts/f198_wiring/run1.json`. Derived from data, the loop's own
functions:

| Today → wired | Cells |
|---|---|
| pilot-kill → pilot-continue | 81 |
| pilot-kill → pilot-kill | 29 |
| pilot-kill → infeasible | 16 |
| pilot-continue → pilot-continue | 6 |
| pilot-continue → infeasible | 4 |
| pilot-continue → pilot-kill | 1 |
| toll → toll | 66 |
| toll → zero-refused | 42 |
| toll → infeasible | 4 |
| infeasible → infeasible | 30 |
| infeasible → zero-refused | 1 |

- Toll verdicts moved by dropping `/ 2`: **1**.
- Unit ratio median 2.00.
- Span ratio median 0.997 (p05 0.59).

The regime-span condition is not modelled (declared), and the script keeps
unlabelled bars (declared, as the L01 script did).

## Simulation

`scripts/mc_f198_pilot_wiring.py` runs 400 worlds per kind and per seed. Each
world is a two-state long-only chain whose completed-trip rate is known in
closed form. In SHIFT worlds the holdout's turnover doubles. Every world runs
through the SHIPPED `trade_unit`, `window_bars_for`, `round_trips` (the
pilot's own count) and `capture_per_trip`. Seeds are fixed 198 and 3738, plus
the run day as the fresh seed.

| Run | I1 window/30 (stationary) | I2 window/30 (shift) | I3 capture exact | I4 K08 relation | Gate |
|---|---|---|---|---|---|
| healthy, seeds 198 and 3738 | 1.000 | 1.000 | 0 of 800 off | 400/400 exact; 400/400 scaled worlds seen | **PASS** |
| healthy, fresh seed 20261119 | 1.000 | 1.000 | 0 of 800 off | as above | **PASS** |
| plant `flips` (the loop before F198) | **0.500** | **0.500** | — | — | FAIL (I1, I2) |
| plant `whole-span` (turnover over dev + holdout) | 1.000 | **0.800** | — | — | FAIL (I2) |
| plant `halve` (flips into `capture_per_trip`) | — | — | **800 of 800 off** | — | FAIL (I3) |

Each plant fails its own invariant and only that one, and the healthy twin
passes all four on the same worlds.

**Scenarios the research covered and the simulation checks.**
- **Slow rules (MOP 2012):** the window lengthens and becomes infeasible instead of being shortened. The `need > dev_n` path is the loop's, unchanged.
- **Reversal:** not modelled. `single_returns` earns the long return on any non-zero position, so the creation engine has no short leg to reverse, and L01's gate covers reversal counting.
- **Scaled positions:** I4. Every scaled world with a size change breaks `flips == opened + completed`, which is the over-count the record must make visible.

## Plants

`tests/test_f198_pilot_trade_unit_wiring.py`: 13 nodes.

- **On HEAD 58937951**, with `fold_refit.py` and `delay_sweep.py` at HEAD bytes: 11 FAILED (every plant), and 2 twins PASSED.
- **After the build:** 13 collected, 13 passed.

## Break-test before adopting

- **Reused holdout:** removed, not added. Turnover is now read on dev bars only (G3).
- **Hindsight labels:** none; positions are causal.
- **Small N per cell:** the window grows, so N rises.
- **Uncounted trials:** none. The zero-refused cells stop before the spawn today, as they did (toll or infeasible); the pilot still registers one trial.
- **Cost differences:** none. Toll capture median ratio 1.008, 1 verdict moved.
- **A settled ruling re-opened:** none. MIN_TRADES, its provenance and R-CL-22's continue/kill stand.
- **An existing module duplicated:** none. `pilot_test.round_trips` is the one counter; `trade_unit` wraps it so the pipeline, the judged row and the pilot row read one copy.

## Agreement

**Agreement:** the three legs agree on the gap.
- The literature puts the floor in completed trades.
- Our stores show flips at 2.00x completed trips, and 81 of 97 count-kills turn when the unit is right.
- The simulation reproduces the half-window exactly: the flips plant reads 0.500.

The legs DISAGREE in one place, and it is the finding the register rows did not state. Fixing the unit alone does not finish the wiring. The whole-series span is a second, smaller error that the store measurement shows only in its tails (p05 0.59) but the simulation isolates cleanly (the shift-world plant reads 0.800). The `/ 2` sites were not errors in themselves, only conversions that become wrong once the source unit is right (the store shows 1 toll verdict moved).
