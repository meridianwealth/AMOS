# R-CL895-1 — on what basis does the data gate's turnover PRIOR count round trips? (CL-937, F254-DATA-GATE-TURNOVER-PRIOR)

Session A14, worktree wt-A14, 2026-11-20 (date -u). Cluster F254-DATA-GATE-TURNOVER-PRIOR (pooled), row CL-937, split out of CL-895 at the F240 build (`research/R-CL895-pilot-unit-other-callers.md` G5). Handed as research by amos-assistant on 2026-11-20. Research needs no hand, so no claim is taken.

**Nothing is changed by this note.** `scripts/loop_background.py`, `adaptive_apex/research/data_gate.py`, `scripts/loop_kk_queue.py`, `scripts/loop_first_pass.py` and `adaptive_apex/health/drill_real.py` stay as they are until Hussain rules.

**Four-step: step 1 of 4**

## 0. The question

CL-937's row (vault `05-build/open-items.md`): *"the data gate's turnover PRIOR is still in position FLIPS: `prepare_instrument` hands the gate `min(TURNOVER.values())`, `loop_kk_queue` and `loop_first_pass` hand it `TURNOVER[family]` / `TRIPS_PER_BAR`, and `drill_real.TURNOVER_FLOOR` mirrors 0.0176; the gate reads it as round trips"*. Its ruling cell asks: *"R-CL895-1: the basis of a round-trip prior (a measured completed-trip table on the Phase 1 basket, or the instrument's own measured minimum)"*.

The gate's arithmetic (`adaptive_apex/research/data_gate.py`, `evaluate`): *"estimated = bars * family_trips_per_bar"* and *"ok = estimated >= minimum_trades_per_cell"*. The ruled wording it implements, from the module docstring: *"R-CL-22's wording is implemented literally: the estimate is `bars x family a-priori turnover`, no rule is bound at this station, and the pilot verifies the actual count later."* The pilot verifies in COMPLETED trades (ledger: *"fewer ACTUAL completed trades than the family minimum (the a-priori sizing was bars x turnover; the pilot is where the real count is verified — R-CL-22's division of labour)"*). The minimum is in completed trades, so the prior that multiplies bars has to be in completed trades too.

## 1. Step 1: each option broken alone on our stores

**Method.** `research/measure_cl895_1_gate_prior.py`, read-only, record `artifacts/cl895_1_gate_prior/step1_run1.json` (measured 2026-11-20, live tree `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`). It reads three things:

- F198's 280 cells (`artifacts/f198_wiring/run1.json`: 10 instruments x 28 families, each cell's flips and completed round trips);
- the live gate store `data/loop_state/bg_data_gate.json` (run_on 2026-11-20, 4,213 records);
- every one of the 1,001 `@1d@` records' daily series from the live cache. Each series is re-labelled with the loop's own `filtered_labels`, and every option's prior goes through the gate's own arithmetic.

**The reconstruction is exact.** On 1,000 of the 1,001 daily records (one has no cache series), the status quo's cannot-test set equals the set the loop wrote: 0 differ. The limit is declared in the script: intraday records (3,212) are not re-labelled, so their cells are read only as written.

### 1.1 What the measurement found before any option is weighed

**F1. The loop's prior is 0.0024, not 0.0176.** `min(TURNOVER.values())` is `log_corridor`'s 0.0024, which has been in the table since 8529976b (2026-09-01). `drill_real.py` says *"TURNOVER_FLOOR = 0.0176          #: min(TURNOVER.values()) — ts_momentum"* (landed 44714850, 2026-10-03), so it has mirrored the wrong figure from the day it landed. CL-937's row inherits that reading (*"`drill_real.TURNOVER_FLOOR` mirrors 0.0176"*). The two owners disagree, and that disagreement is a finding under R4 (a). It moves no drill verdict: `drill_real.real_gate`'s `gate_fn` returns on hard checks and waivers only (*"if hard: return False, "data_gate." + hard[0]"*), and cells are never read there.

**F2. The cell reading is close to a constant.** On the daily records, 2,990 of the 2,991 regime cells read CANNOT-TEST at 0.0024. A cell needs 12,500 bars to be testable (30 / 0.0024). Bars per cell are p05 85, median 1,062, p95 6,292, max 13,155. In the whole store, 9,883 of 11,380 cells are untestable, in 3,529 of the 4,213 records. Taking the most demanding prior across all families means only the long intraday series ever clear it.

**F3. No verdict reads the cells.** `evaluate` sets *"ready = not hard_failures"*, so cells take no part. The loop's own call says it *"changes no verdict here"* (`creation_feedback.data_gate_record`, *"use": "recorded, gates nothing here (item 14 S2)"*). There are two readers:

- `prospecting/handoff.gate_finding` prints *"untestable cells"* only on a NOT-ready record;
- `reporting/failure_learning.data_gate_line` counts cells over `not_ready` records only.

Of the 3,529 records with an untestable cell, 2,926 are READY, and nothing reads their cells. On the other 603, the cells appear only as text and a count. `loop_kk_queue` gates on `verdict.ready` and records `cannot_test` without reading it. `loop_first_pass` does the same.

**F4. The flips-to-trips ratio is 2.00 to 2.05 in every family that completes a trip** (Phase 1 basket of six series, F198's cells: `log_corridor` 2.04, `ma_crossover` 2.05, every other family 2.00 or 2.01). A long-or-flat rule makes two flips per round trip, so this ratio is exact arithmetic. Against the TRUE completed rate of the same family (`log_corridor`) on each of F198's 10 instruments, today's 0.0024 is too large by a median of 2.17 (min 1.55 XOM, max 2.32 ETH).

**F5. The table itself is stale for several families.** Re-measured on F198's longer series, in flips per bar (recorded / now):

- `rsi_reversion` 0.0125 / 0.0214
- `stretch_reversion` 0.0207 / 0.0357
- `breakout` 0.0271 / 0.0442
- `seasonality` 0.0483 / 0.0892

The binding minimum is still current: `log_corridor` reads 0.0024 / 0.0024.

**F6. Two families complete NO trip on any daily close series:** `intraday_momentum` (table 0.0399) and `nr7_close` (table 0.1314), at 0 of 10 instruments. `dead_cat` completes none on EURUSD, ISUS and SPY.

### 1.2 The options, each broken alone

| | The prior the gate multiplies bars by | Figure (completed trips per bar unless named) |
|---|---|---|
| SQ | as built: `min(TURNOVER.values())`, in FLIPS | 0.0024 flips (`log_corridor`) |
| A0 | a per-family COMPLETED-trip table measured on the Phase 1 basket; the gate reads its minimum, as the row's first basis states it | 0.0 |
| A | A0 with the minimum over families that complete at least one trip | 0.00120 (`log_corridor`) |
| B | the instrument's OWN measured minimum over the families, on its development span (the row's second basis) | per instrument 0.0, or 0.00015 to 0.00118 over nonzero families |
| C | the flips table divided by the measured unit ratio, 2 (no new measurement) | 0.0012 |
| D | no a-priori prior: the gate reports bars per cell and the pilot alone counts trips | none |
| M | (a contrast, not a proposal) align the loop to the drill's mirror, 0.0176 | 0.0176 flips |

Daily cells testable, out of 2,991 (from the record): SQ 1, A0 0, A 0, B (at the basket's least nonzero own-minimum) 0, C 0, M 723.

**SQ, as built.**
1. The unit is wrong. The estimate claims *"estimated trades"* and runs 1.55 to 2.32 times the true completed count of its own family (F4).
2. The drill's mirror disagrees with it (F1).
3. On daily data the reading is constant at cannot-test (F2), so the record's stated basis, *"can_test is the conservative reading across families"*, is true but says nothing.
4. The table is stale in four families (F5). This does not bite yet, because the minimum is current.
5. **What survives:** no verdict moves (F3), and R-CL-22's division of labour holds, because the pilot verifies in completed trades.

**A0, the measured table, read at its minimum.**
1. The minimum is 0.0 (F6), because a family that completes no trip on closes enters the minimum. Every cell of every instrument becomes cannot-test whatever its depth, so the cell reading becomes literally constant.
2. Repairing that needs a scope rule (which families enter the minimum on which bar size). That is a new decision, not a measurement.
3. It is a NEW table in a gate's path, the delegation interval's *"NEW NUMBER in a decision path"*, and goes stale the way F5 shows the current table has.

**A, A0 with the zero families dropped.**
1. 0.00120 equals C (0.0012) to 0.2%, because the ratio is 2 by arithmetic (F4). The new measurement buys nothing C does not already have.
2. All 2,991 daily cells read cannot-test, so it is still constant (F2).
3. The per-bar rate is measured on DAILY bars and applied to 15m, 1h, 4h and 8h records (3,212 of 4,213). A rule's trips per bar are not invariant to bar size, so this applies to every table option (SQ, A, C, M).
4. The re-measured table would itself go stale (F5).
5. Which families are dropped is a scope rule again.

**B, the instrument's own minimum.**
1. The raw minimum is 0.0 on all 10 instruments (F6). Even over nonzero families it is set by one rule's thinness: XOM's is `dead_cat` at 0.00015, which needs 200,000 bars per cell, so nothing on XOM is ever testable. The spread across instruments is about 8x (0.00015 to 0.00118).
2. It runs every family's position pass on every record each night: 24+ families x 4,213 records, against one pass today. It also binds rules at the gate, which R-CL-22's wording forbids (*"no rule is bound at this station"*). That re-opens a settled ruling.
3. Measured on the development span (to keep holdout out, F198 G3) and applied to cells counted on the WHOLE labelled series, it mixes spans.
4. What it fixes that A and C do not: the bar-size mismatch, because it is measured on the instrument's own bars.

**C, the flips table halved.**
1. No new measurement. The factor is F198's measured unit ratio (derived from data, 237 cells, median 2.00) and is exact for a long-or-flat rule.
2. It inherits F5's staleness and the bar-size mismatch.
3. On daily data the reading stays constant at cannot-test (F2).
4. It is still a figure in the gate's path, but a unit conversion of a figure already there, not a new number.
5. **What it fixes:** the record's *"estimated trades"* becomes true in its unit, the drill can mirror it, and the gate's estimate stops claiming twice the depth the pilot will find.

**D, no a-priori prior.**
1. It re-opens R-CL-22, whose wording is *"bars x family a-priori turnover"* at this station. That is a settled ruling.
2. `failure_learning.data_gate_line`'s *"untestable cell(s) counted"* would read 0 on every record. The answer would read "no cell is untestable", which a reader takes as depth, not as "not asked": a silent zero.
3. **What survives:** the pilot already measures every cell's own completed trips (F198, F240), so no verdict depends on the prior.

**M, the 0.0176 mirror (contrast only).** It is `ts_momentum`'s flips, not the minimum, so the record's stated basis (*"the most demanding family turnover prior"*) would become false. It is still in flips (x2). It is the only figure under which daily cells read testable (723), and only because it is both the wrong family and the wrong unit.

### 1.3 What step 1 leaves for steps 2 and 3

- Every basis the row names (A0, B) reads 0.0 on our stores as stated, and neither can be used without a scope rule the row does not name.
- No option moves a verdict (F3). What the options decide is whether the record tells the truth in its own unit (*"estimated trades"*) and whether the drill tests the figure the loop uses.
- The per-cell reading is near-constant under every round-trip basis (F2). That is a property of taking a cross-family minimum on daily bars. It is not settled by any of these options, and step 3 has to say whether it is in this ruling's scope.
- The bar-size mismatch affects every table option and only B escapes it, at the cost of a settled ruling. Step 2 owes the sources on whether a per-bar turnover measured at one bar size transfers to another.
