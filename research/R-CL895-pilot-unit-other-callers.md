# R-CL895 — the pilot's trade unit in the callers outside the live loop (F240 / CL-895)

*Session A4, worktree wt-A4, 2026-11-20. Cluster F240-PILOT-UNIT-OTHER-CALLERS,
dispatched from batch B-8 (Hussain, 2026-11-20: "b-8 is approved"). Split out of
F198 at A1's hand-off (addendum 1367). F198's note
(`research/R-F198-pilot-trade-unit-wiring.md`) and L01's
(`research/R-CL37-38-pilot-trade-unit.md`) carry the graded sources, the
measured unit ratio (2.00 on 237 cells) and the loop's wiring; they stand and
are not repeated. This note covers the callers F198 left as LEFTOVERS.*

## Route (R4)

**The claim, with its file and quote.** The callers outside
`run_cell_pipeline` size and count in position FLIPS. Four examples from head
3d7fcd36:

- `scripts/counterfactual_cost_rejudge.py`, `_judge_cell`: *"`trips_bar = (flips / len(posmap)) if posmap else 0.0`"* and *"`trips_bar = trips_bar or lb.TURNOVER.get(family, 0.02)`"*. This is the loop's pre-F198 text, copied.
- `scripts/run_convention_recheck.py`: *"`lb.TURNOVER.get(fam, 0.02), dict(params), as_of, pool_ids,`"*, handed to `judge_survivor` as `trips`.
- `adaptive_apex/research/presample_rejudge.py`, `fixed_rule_trips`: *"`return (flips / n) if n and flips else default`"*.
- `scripts/loop_kk_queue.py`: *"`trips_per_bar=TURNOVER[family],`"* into `run_pilot`, with no `in_sample_positions`.

**Step 2, the failing thing's OWN docstring, answered.**
`pilot_test.window_bars_for`: *"`trips_per_bar` is ... **in COMPLETED ROUND
TRIPS per bar** ... a caller passing position FLIPS per bar sizes a window
that holds half the trades"*. The `TURNOVER` table's own comment in
`scripts/loop_background.py` says it was *"measured the same way (flips per
bar of the candidate)"*.

**Step 4, who consumes the value**, added one fact the register row did not
state. `judge_survivor` reads `trips` only at *"`cost_sr = (trips *
bars_per_year * cost) / vol_ann`"*, which feeds the `cost_speed_limit` door
(`adaptive_apex/research/robustness_gate.py`, *"`passed=cost_sr_per_year <=
family_cost_ceiling`"*). Under `judged_object == "station"` it OVERRIDES the
argument: *"`trips = _sd.round_trips_per_bar(_sb, _dev_raw)`"*.
`run_bound_rejudge` judges as `"station"`, so its `TURNOVER` read is dead
today. The other two re-judges judge as `"candidate"`, so theirs is live.

**Step 5, the store.**
- The live `bg_failures.jsonl` and `bg_passes.jsonl` hold 4 pre-sample re-judgement rows (`row["presample"]`) and 0 bound re-judge rows.
- `data/tester/convention_recheck.jsonl` does not exist: the counted re-check has not run, and it waits on R-CL814-2 (addendum 1368).

## Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1. Unit: the callers hand flips where completed round trips are meant | the quotes above; the TURNOVER comment says "flips per bar"; measured handed/dev ratio 1.87 to 2.10 on the 4 store rows | — | **holds** |
| G2. Span: `fixed_rule_trips` reads the whole block, holdout included | its loop runs `range(warmup, len(series))` | the judge's own dev span is a cut of the same block; the measured ratio is near 2, so span is second order | **holds, small** (as F198 G3); simulation J2 isolates it (1.25 on shift worlds) |
| G3. Count: the pilots count net-return runs, because no positions are handed | `run_pilot`'s docstring: *"A caller that supplies none gets the return-runs approximation"*; L01 measured 0.73x to 2.15x | — | **holds** in every `loop_*` caller and in the counterfactual re-judge |
| G4. The bound re-judge's TURNOVER moves its verdicts | — | `judged_object="station"` overrides `trips` (step 4) | **rejected**: no verdict moves. It is fixed anyway so a later change of the judged object cannot read flips |
| G5. The data-gate PRIOR (`prepare_instrument`'s `min(TURNOVER.values())`; the gate calls in `loop_kk_queue` and `loop_first_pass`; `drill_real.TURNOVER_FLOOR`) is the same defect | it is in flips | it is an instrument-level prior, read before any rule runs; fixing it needs a round-trip TABLE that does not exist, which is a new number | **holds, and NOT built here**: see Classification |

## Gap

Missing: the pilot callers and the re-judges outside the live loop have no
single trade unit.

What they do today in its absence:
- they size the pilot window from a flips table, so it holds about half the trips the pilot then demands (simulation: 0.50 of 30);
- they count those trips off net-return runs;
- two re-judges charge the judge's cost door about twice the cost (measured 1.87x to 2.10x).

## Classification

Against the delegation interval:
- money, venue order, universe, compliance: **no**;
- a §51 or §46.3 amendment: **no**;
- an append-only rewrite: **no**;
- an external send: **no**.

**A NEW NUMBER in a decision path: no, for what is built.** Every caller now
measures its own cell's development positions with the shipped `trade_unit`.
No table is read and none is introduced. The `TURNOVER` fallback is removed
from these paths, not replaced. `MIN_TRADES`, the toll multiple and the cap
stand. L01 and F198 recorded *"Rulings: none"* for this unit correction, and
that is not re-asked (R2).

**G5 IS a new number and is parked.** The data gate's prior is read per
instrument, before any rule runs, so no cell's positions exist yet. A
round-trip prior needs either a new per-family table (a new figure, derived
from data) or a changed basis (the instrument's own measured minimum). Either
is a figure in a gate's path. It goes to Hussain as **R-CL895-1** with a
recommendation, through amos-assistant, and nothing is built for it.

## Pre-mortem

Assume this fix has failed a month from now. Why?

1. **Alignment.** The positions handed to `run_pilot` are off by a bar against `in_sample`. Guard: `cell_dev_unit` takes the in-sample DATES the caller hands the pilot, and the plant `test_cell_dev_unit_aligns_positions_with_the_dates_handed` checks it against an independent count. Simulation J3 checks it on 300 worlds per seed (0 misaligned).
2. **A pair or rotation caller has no positions.** `loop_kk_queue._screen_carry` (the ISUS/BTC-USD ratio rotation) is always invested. `run_specifications.ratio_rotation` exports no position sequence. Its `trips` is switches per held bar, a reversal count, so the unit is already round trips. It is exempted BY NAME in the plant and named as a LIMIT.
3. **The re-judges' cost door moves.** Measured: 1 of 4 store rows' cost door would read PASSED instead of FAILED. 0 final verdicts move, because all 4 fail sample_sufficiency and kc1 to kc3 as well. Nothing is re-written: the rows stand as recorded (append-only).
4. **A zero-trip cell.** Before, a table filled a zero; now a zero is a zero. The pilot callers refuse ex ante (`loop_kk_queue`), or `window_bars_for` refuses, as its docstring says. The counterfactual re-judge reads it as infeasible. The re-judges hand 0.0, which is the true count.

## Research, graded

F198's table stands: Lo 2002 (A), NFA "round turn" (A, definition),
Moskowitz-Ooi-Pedersen 2012 (A, contrary on slow rules), Tomasini & Jaekle
2009 (B, sells the book), Bailey et al. 2014 (B, contrary on span). One source
is new to the re-judge leg:

| Grade | Source | Contribution |
|---|---|---|
| A | Lo, *The Statistics of Sharpe Ratios*, FAJ 2002 | a cost charged per trade must be counted in the trades it is stated in; `cost` here is a ROUND-TRIP cost (`cell_cost`), so `trips` is round trips |
| A (contrary) | Moskowitz, Ooi & Pedersen 2012 | slow rules legitimately complete few trips: a zero is honest, never a table's figure |
| B (contrary on span) | Bailey, Borwein, López de Prado & Zhu 2014 | any holdout information in a development-time input inflates it, so the re-judges read the dev span only |

## Reconciliation

- **Code** (what runs): the loop is in round trips since F198, and these callers are still in flips.
- **Vault** (what was ruled or intended): F198's addendum 1367 named these callers as a LEFTOVER (*"the pilot callers outside the live loop and the data gate's turnover prior still read the flips-unit TURNOVER tables `CL-895`"*). The cluster note asks that the re-judges *"need their own measurement before any change"*.
- **Research**: the floor and the cost are stated in round trips.

The cause is an **unbuilt intent**: F198 wired the loop and left these callers
by name. One owner disagreement (R4 (a)): the cluster note groups the data-gate
prior with the callers, but the prior has no positions to measure. That
disagreement is the finding behind R-CL895-1.

## Own measurement

Measured on this tree with `research/measure_cl895_rejudge_trips.py`, reading
the live tree's stores and presample cache (read-only). Artifact:
`artifacts/f240_rejudge_trips/run1.json`. Derived from data.

| Row | Family | Handed / dev round-trip rate | Cost door recorded | Corrected | Other failed doors |
|---|---|---|---|---|---|
| S-BG-13075-PRE | rsi_reversion | 1.872 | PASSED | PASSED | 4 |
| S-BG-15616-PRE | stoch_rsi | 2.100 | FAILED | FAILED | 4 |
| S-BG-13077-PRE | stoch_rsi | 1.985 | PASSED | PASSED | 4 |
| S-BG-12075-PRE | stoch_rsi | 2.056 | FAILED | **PASSED** | 4 |

- **Final verdicts moved: 0 of 4.**
- **Cost doors moved: 1 of 4.**
- Limit: the presample cache is today's, so a block re-fetched since 2026-10-13 may differ from the one judged. The ratio is a property of the rule's unit, not of the bytes.

## Simulation

**Simulation leg:** scripts/mc_cl895_rejudge_trips.py

`scripts/mc_cl895_rejudge_trips.py` (R24 literal) runs 300 worlds per kind and
per seed through the SHIPPED `dev_trips_per_bar`, `cell_dev_unit`,
`rule_positions`, `window_bars_for` and `round_trips`. Each world is a
long/flat rule whose positions follow a two-state chain with closed-form
completed-trip rate. SHIFT worlds double the turnover in the holdout.

| Run | J1 handed / truth (stationary) | J2 (shift) | J3 window trips / 30 | Gate |
|---|---|---|---|---|
| healthy, seeds 895 and 20240 | 1.001, 0.999 | 1.002, 1.002 | 1.0, 1.0 (0 misaligned) | **PASS** |
| healthy, fresh seed 20261120 | 0.997 | 1.004 | 1.0 | **PASS** |
| plant `flips` (HEAD's `fixed_rule_trips`, the TURNOVER unit) | **2.004, 2.009** | **2.511, 2.498** | **0.5, 0.5** | FAIL |
| plant `whole-span` | 1.002, 1.003 | **1.253, 1.248** | 1.0, 1.0 | FAIL (J2 only) |

**Scenarios the research covered and the simulation checks.**
- **Slow rules (MOP 2012):** the window lengthens and is refused, never shortened. J3 sizes from the measured rate, and `need > dev_n` stays the caller's refusal.
- **Holdout leakage (Bailey et al.):** J2.
- **Reversal and scaled positions:** not modelled here. They are F198's I4 and L01's gate, and the counting functions are the same shipped ones.

## Plants

`tests/test_f240_pilot_unit_other_callers.py`: 24 nodes.
- **On HEAD 3d7fcd36** (the HEAD tree exported to the scratchpad): 18 FAILED, 6 PASSED. The 6 are the twin and the call sites that already handed no table.
- **After the build:** 24 collected, 24 passed.

## Break-test before adopting

- **Reused holdout:** removed, not added. Trips are read on the dev span only.
- **Hindsight labels:** none. Positions are walked causally through `StepView`.
- **Small N per cell:** the pilot windows grow, so N rises.
- **Uncounted trials:** none are added. `loop_kk_queue` skips a zero-trip cell BEFORE any screen or spawn, the same ex-ante route as its infeasible window.
- **Cost differences:** the re-judges' cost door is charged in the cost's own unit. 1 of 4 recorded doors moves, and 0 verdicts.
- **A settled ruling re-opened:** none. MIN_TRADES, R-CL-22, R-CL814-1 and R-CL476-1 stand. The convention re-check's counted run still waits on R-CL814-2.
- **An existing module duplicated:**
  - `pilot_test.trade_unit` is the one counter.
  - `rule_positions` overlaps `fill_convention.positions_for`. The latter hands the rule the WHOLE series. `rule_positions` walks it through `StepView`, as the loop has done since CL-851. It is kept and named here.
  - `presample_rejudge.fixed_rule_trips` now delegates to `dev_trips_per_bar`, so there is one copy.

## Agreement

**Agreement:** the three legs agree.
- The research states the cost and the floor in round trips.
- The store shows the handed figure at 1.87x to 2.10x of the dev round-trip rate.
- The simulation reproduces the factor of 2 exactly (J1 2.00 under the flips plant).

They DISAGREE in two places:
- the cluster note groups the data-gate prior (G5) with the callers, but it cannot be measured per cell, so it becomes a ruling (R-CL895-1) and is not built;
- the bound re-judge's table read moves nothing (G4), because the station overrides it. That is a fact the register row did not state.

## Build as landed, and the one change the focused set forced (2026-11-20)

The first build measured the re-judges' trips in the CALLERS
(`dev_trips_per_bar` in `run_convention_recheck` and `run_bound_rejudge`). The
focused set read 21 failures, and all 21 were this build's:

- `tests/test_f153_rerun.py` (18): its loop stand-in carries no `rs.SINGLE`, because the bound re-judge never needed one;
- `tests/test_cl814_convention_recheck.py` (3): its stand-in series is not ISO-dated (`2020-15-..`), so `holdout.boundary_for_dated` raised `HoldoutUndefinable` in the caller, before a stubbed judge that never measures.

Neither check was changed (R3). The finding is a design one. The CONSUMER
knows its own development span, so the measurement belongs in
`judge_survivor`, not in each caller. `judge_survivor` now measures when it is
handed `trips=None`: `pilot_test.cell_dev_unit` over its own `dated[:dev_n]`,
the span its cost door already reads. The station branch is unchanged and
still overrides. `run_convention_recheck` and `run_bound_rejudge` hand `None`
and read nothing themselves. A later re-judge cannot hand a table by omission,
because a missing rate is measured, never filled. The loop's own call is
unchanged: it hands the pilot's measured round-trip rate.

`run_presample_rejudge` keeps `presample_rejudge.fixed_rule_trips`, now
`dev_trips_per_bar`. It measures the same quantity on the same labelled
development span as the judge, so the two agree by construction.

Plant added: `test_the_judge_measures_its_own_dev_round_trips_when_handed_none`.
The three files run together read 69 passed.
