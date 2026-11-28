# R-CL37/38 — The pilot's trade unit: one definition for sizing and verification

*Research, break tests and the plan for the first fault-log fold (`L01
CR-PILOT-TRADE-UNIT`, register row; vault `05-build/fault-build-order.md` is
the method's VIEW). Fault rows CL-37 and CL-38 of the fault log at the end of
`05-build/open-items.md`, re-verified 2026-10-05. Three legs and an Agreement
line, per I43's pin.*

## 1. The gap, named (R3)

| Row | Where | What it admits today | What it cannot see |
|---|---|---|---|
| CL-37 | every caller of `pilot_test.window_bars_for` — `scripts/loop_background.py` (live), `scripts/counterfactual_cost_rejudge.py`, `scripts/loop_kk_queue.py` (via the `TURNOVER` table), `scripts/loop_first_pass.py`, `scripts/loop_extended_pilots.py` | `trips_per_bar = flips / len(posmap)` — position FLIPS per bar handed to a function whose docstring and whose consumer (`minimum_trades`) mean COMPLETED ROUND TRIPS. A round trip is two flips, so the window holds half the trades the pilot then demands | the unit: nothing in the pilot declared it, and the loop divides by two at its toll gate and its trips/yr cap but not at the window |
| CL-38 | `pilot_test._count_round_trips` | completed trades read off the NET-RETURN stream as runs of non-zero bars: a flat close inside a position splits a trip, the half-cost charged on a change bar makes the flat bar between an exit and a re-entry non-zero and merges two; and a run STARTED is counted, so an open last trip counts as completed | the position sequence — the pilot never received it |

**What the system does in their absence:** the pilot's verdict is set by two
arithmetic errors rather than by the strategy. AMD cells pass because the
over-count cancels the half-sized window; most others die. The measured
respawn (`measured = completed_trades / window_bars`) inherits the wrong count
and re-sizes the second attempt from it.

**One mechanism, not two.** Both rows name the same quantity — the pilot's
completed-trade count — at the two places it is produced (the window that must
hold it, the counter that verifies it), on one call path
(`loop_background → run_pilot`), owned by one module. A fix to either alone
leaves the verdict set by the other; the loop's own arithmetic proves it: the
AMD cells that CONTINUE today do so only because both errors are present.

## 2. Leg 1 — the estate's own record first (R4 step 1), measured 2026-10-05

`scripts/measure_pilot_trade_unit.py` (new — no harness reproduced the rows'
figures) over the loop's own functions and the six cached series the rows
name plus the two ratified traded instruments; artifact
`artifacts/measure_pilot_trade_unit.json`.

| figure | the row said (2026-09-27) | measured today | outcome |
|---|---|---|---|
| true round trips completed inside the flips-sized window, named families | 10 to 23, never 30 (14 cells) | **11 to 23, never 30** (24 cells; 0 of 24 reach the minimum) | LIVE |
| pool resolutions "N completed trades against a minimum of M" vs continue | 10,065 vs 5,098 | **23,360 vs 5,808** (11,679 in the pre-September form, 11,681 in the current); median N/M **0.57**; 16,997 of the kills sit in 0.5 ≤ N/M < 1, the band a window of the right unit plausibly clears | LIVE — and grown: the kill share is 80% of pilot resolutions, not two-thirds |
| full-series counted / true (CL-38) | AMD/ts_momentum 2.00x, breakout 1.66x, stretch 1.39x; EURUSD 0.87x, BTC 0.81x | AMD/ts_momentum **1.98x** (226 vs 114), breakout 1.65x, stretch 1.39x, rsi 2.15x; EURUSD/ts_momentum 0.89x (0.878 ma_cross), BTC/ts_momentum 0.81x; range 0.73x to 2.15x over the named cells | LIVE |
| verdicts over all 117 cells | — | today's arithmetic kills 103 of 117; window in trips + count from positions kills 52 of 117, of which many are the doubled window exceeding the development span (the data gate's "infeasible ex ante", not a pilot kill) | derived from data |

A FOURTH SITE, found while measuring: the loop's `TURNOVER` table (the data
gate's `family_trips_per_bar`, `loop_kk_queue`'s sizing) is documented as
*"position flips per bar"* and labelled trips, and `scripts/phase1_measurements.py`'s
`turnover_table` counts the same return runs. The data gate's
`estimated = bars × family_trips_per_bar` is therefore about 2x the trades a
cell will actually complete. Named here and on the register row; not built in
this act (the table lives in the creation track's file, in flight).

## 3. Leg 2 — the literature, graded

| Grade | Source | Quote / what it contributes |
|---|---|---|
| A | Lo, *The Statistics of Sharpe Ratios*, FAJ 2002 (PDF read) | *"the variances of both estimators approach zero as T increases, reflecting the fact that the estimation errors become smaller as the sample size grows"*; *"for any given sample size T, larger Sharpe ratios imply larger standard errors"*. The precision unit of a performance statistic is the number of RETURN OBSERVATIONS, never the trade count. **Contrary to the premise that a trade floor is a significance test** — it is a TURNOVER floor, and this act does not sell it as more |
| A | Bailey & López de Prado 2012, via López de Prado's *Sharp Razor* slides (PDF read, slide 20): *"How long should a track record be in order to have statistical confidence that its Sharpe ratio is above a given threshold?"* — MinTRL in **observations**, with Lo's variance *"where n is the number of observations"* (slide 8) | the estate's ratified statistical door (R-CL-15, addendum 104) already answers the sufficiency question in the right unit. The pilot's 30 is therefore a floor on turnover evidence, kept as the loop's a-priori number, and nothing here moves it |
| A (definition) | National Futures Association, round turn — *"all transactions where an actual futures position is closed out or offset"* (quoted via a secondary copy; the CFTC glossary page truncates before R) | a trade COMPLETES when the position is closed out: the definition the position sequence implements and the return stream cannot |
| B | Tomasini & Jaekle, *Trading Systems* (2009; summary read, book not in hand): ~30 observations per optimised parameter as a directional rule of thumb | shapes nothing new: it is the CLT folklore addendum 104 already graded, and it is stated in TRADES — so a floor stated in trades must be counted in trades |
| B | the estate's own addenda 99 and 104 (self-published): *"the '30 trades' rule sits on vendor pages selling backtesting tools and rests on the central limit theorem rather than on any measurement"*; MinTRL recommended for the pilot, not adopted | shapes: the correction here is to the UNIT of the ruled floor, not to the floor; sizing the pilot by MinTRL remains the recorded recommendation and needs its own act |
| C | vendor and blog pages on "30 / 100 trades minimum" (tradeciety, medium, edgeflo) | not leaned on; named because the loop's constant descends from them |
| A (contrary) | Moskowitz, Ooi & Pedersen, *Time Series Momentum*, JFE 2012 | long-hold rules legitimately complete few trips. A window in the right unit is twice as long and more cells become INFEASIBLE on the development span (measured: the corrected window exceeds `dev_n` on 25 of 117 cells). That is the honest state — the data gate's remedy routes — and never a reason to keep a half window that reads feasible |

## 4. Leg 3 — simulation: `scripts/mc_pilot_trade_unit.py` (400 worlds, seed 20261005; `artifacts/mc_pilot_trade_unit.json`)

Seeded Markov position sequences with planted (opened, completed) truth —
long-only, reversing and scaled — and net returns in the loop's own
convention. Six invariants; four plants. Clean: I1–I6 OK. **Every plant RED:**
the flips sizing (I2 reads ~0.5 against 0.99), the runs counter (I3), the
slice without `prior` (I3, on the 21 worlds where a trip completes on the
window's first bar), the sign-blind counter (I1 on scaled worlds). The
known-good world passes under both counters, which is the approximation's
remaining domain stated as a fact.

## 5. Checked before adopting

No reused holdout — the window stays immediately before the holdout, longer,
and a window the span cannot hold is REFUSED (I45's bound, same shape). No
hindsight labels — positions are the rule's own causal output. N per cell
RISES (the window doubles). No uncounted trial — the pilot still registers one
trial per run. No cost change. **No settled ruling re-opened:** R-CL-22's
continue/kill stands, `MIN_TRADES = 30` and its provenance stand, v21 line 24
(thresholds ruled before the batch) stands — the window rule's own words are
*"the family's minimum completed-trade count"*, and this act makes the code
mean them. No duplicate module: `round_trips` is the only positions-based
counter in the estate (inventory `--check round_trip` returns cost modules
only), and `_count_round_trips` is kept as the declared fallback, not a second
definition.

## 6. Design — components, one line each

1. `pilot_test.round_trips(positions, prior=)` — (opened, completed); reversal = complete + open; sign only. **Built.**
2. `pilot_test.trips_per_bar_from_positions` — completed/bar, the figure `window_bars_for` wants. **Built.**
3. `run_pilot(in_sample_positions=)` — counts from positions, says so in `count_basis` and the reason; wrong length REFUSED; absent → the approximation, DECLARED. **Built.**
4. The live caller `scripts/loop_background.py` — THREE lines, not one: `trips_bar = trips_per_bar_from_positions(...)`, pass `in_sample_positions`, and DROP the two `/ 2` at the trips/yr cap and the toll gate, which were correcting the flips unit locally and would halve a correct figure. The creation track's step (file in flight). **Named.**
5. The other callers — `counterfactual_cost_rejudge.py` (has posmap; two lines), `loop_kk_queue.py`, `loop_first_pass.py`, `loop_extended_pilots.py` (size from `TURNOVER`, which is in flips). **Named.**
6. `TURNOVER` and `scripts/phase1_measurements.turnover_table` — re-derive in completed trips via `round_trips` so the data gate's estimate stops reading 2x. **Named.**

Rulings: none. A unit correction moves no threshold and re-opens no ruling.

**Agreement:** the three legs agree — the literature defines a completed
trade as a closed-out position and puts statistical sufficiency in
observations (so the floor is a turnover floor, counted in the unit it is
stated in); the record shows both halves of the pilot off by the unit, in the
directions the log said and at the magnitudes it said; the simulation shows
the one definition exact where the approximation fails and agreeing where the
approximation's old docstring said it held. Where they disagree is the
consequence the fault log did not state: a window in the right unit is twice
as long, so the honest effect of the correction is fewer pilot kills AND more
cells refused ex ante as infeasible — the information was never there, and the
half window had been hiding that too.
