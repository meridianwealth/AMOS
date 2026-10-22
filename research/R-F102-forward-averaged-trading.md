# R-F102 — Trading the averaged position forward (CL-348)

*Session adaptive-apex-oneclick-prod-2f, 2026-10-22. Cluster
F102-FORWARD-AVERAGED-TRADING, handed by Hussain in session. One row: CL-348,
logged by this same session's F12 build (addendum 843). The rulings it stands
on are addendum 814, verbatim "yes, recommendation taken": CL-326 — the station
trades ONE averaged position and pays fees only on its changes; R-F12-4 — the
object is (A) the ensemble.*

## 0. Pre-registration — written and committed BEFORE any measurement

*§0 is not edited after its commit except by dated strike. Sections 1 onward
are written after the runs.*

### 0.1 The gap (R3), named before the build

**Missing:** the forward stage cannot carry a fractional position. T0 hands
every strategy the family's cited grid point (`scripts/t0_parity_run.py`:
*"params = ({} if family == "buy_and_hold" else rs.GRIDS[family][1])"*) and
reduces the rule's position to a bit (`t0_parity._rule_signals`:
*"out[series[i][0]] = int(bool(pos))"*); T1's engine knows two states, held
and flat; the three replays of admitted strategies (`research/held_book.py`,
`research/forward_edge_check.py`, `scripts/measure_strategy_metrics.py`)
re-derive a strategy as its point.

**What the system does today in its absence:** since 2026-10-20 a creation
pass judged on the station is HELD at intake, WAITS ON AVERAGED TRADING
(`testing/forward_holds.py`), re-asked every sweep and never admitted. No such
pass exists yet (newest pass 2026-10-02, `data/loop_state/bg_passes.jsonl`), so
the hold has withheld nothing so far and the build moves no running strategy.

**What the mechanism does that no check requires:** it carries the judged
object itself — the frozen member set, its bets and its weighting — through
intake, T0, T1, T2's restatement and the replays, refuses a member set that has
drifted from the one creation judged, and records every partial order at its
own size so no reader can mistake a 0.2 step for a full fill.

### 0.2 What is fixed by ruling, and what the build decides

Fixed, not re-opened: the object (814) and the forward stage's pessimisms,
T-R1 — one bar of delay, the full declared side cost on every fill, an
optimistic fill unrepresentable.

Decided by the build, each pre-registered here:

* **D1 — how a fractional target is executed between changes** (E1 below).
  Candidates: (a) rebalance to weight p̄ every bar, paying for the drift
  trades; (b) hold units between changes of p̄ and, at a change, trade to
  p̄ × equity; (c) at a change, trade only Δp̄ × equity, except at 0 and 1,
  where the trade goes to flat or fully in. A scheme that rebalances drift
  without paying for it is excluded before measuring: it is an optimistic fill
  and T-R1 makes those unrepresentable (`kill_criteria.build_exposure_curve`
  does exactly that, correctly for JUDGING, and is not a candidate for
  TRADING).
* **D2 — the restatement of a partial order** (`framework_deployment.restate`).
  The flat per-order term is a fixed currency fee, so in bps of an order of
  qty q of the deployed unit it is flat/q. Pre-registered: the flat part is
  divided by q; the impact part is left at its full-size bps, which no concave
  impact model can make smaller than the partial order's (the conservative
  direction). No figure moves for a q = 1 fill.
* **D3 — the evidence unit.** Not changed: the sizer already counts return
  observations (`evidence_sizing.MIN_FORWARD_OBS`, the MinTRL unit), and T2's
  30-fill floor (T-R3, ruled) counts execution samples, of which each partial
  order is one. Recorded, measured in E4, and not moved by this build.

### 0.3 Experiments and their rules, fixed now

On the 110 real cells of the F12 run (`scripts/mc_f12_station.py`
`real_cells`: 22 `EFFECTS` families × CL-18's five cached series), each at its
instrument's class side cost as T1 charges it (`asset_access.SIDE_COST_BY_CLASS`,
or the instrument's own registered round trip halved where the class table has
none). Reference stream: the station's own exposure curve
(`kill_criteria.build_exposure_curve`) on the position DELAYED one bar, so the
comparison isolates the execution scheme from T-R1's deliberate delay.

* **E1 (D1).** Per cell and scheme: TE = annualised standard deviation of the
  daily log difference (executed − reference); shortfall = annualised mean of
  it; orders per year. A flat per-order fee of USD 2.00 (IBKR's fx minimum,
  the registry's) at a USD 5,000 unit is charged per order for the flat-fee
  classes (equity, fx) and none for crypto. **Rule:** a scheme PASSES on a cell
  if |median shortfall| ≤ 10% of the reference's |annualised net mean| or
  ≤ 25 bps a year, whichever is larger, and TE ≤ 0.25 × the reference's
  annualised σ. The scheme adopted is the one passing on the most cells; a tie
  within 5 cells goes to the lower median TE. If no scheme passes on half the
  cells, the finding is that the station's stream cannot be traded faithfully
  and nothing is adopted.
* **E2 (finding only).** Per cell: mean of (exact constant-mix log return −
  p̄·logret) against ½p̄(1−p̄)σ². The creation stream is called biased if
  |mean bias| exceeds 5% of the gross mean return on more than a quarter of
  cells; a bias is routed as a fault, never fixed here.
* **E3 (finding only, for a ruling).** The flat-fee break-even: per flat-fee
  cell, the notional at which (b)'s per-order flat fees equal the station's
  net-of-cost advantage over the cited point. Reported; buffering small steps
  changes the judged object and is Hussain's, never a build default.
* **E4 (D3, finding only).** Zero-edge worlds (each real cell's returns
  shuffled, seed fixed below): the share of worlds whose orders reach 30, and
  whose Σ|Δp̄|/2 does, against the share whose return count does.
* **E5 (finding only).** Netting: Σ over members of their own turnover / N
  against Σ|Δp̄|, and the bars with opposite-direction member turns.

### 0.4 Invariants of the build, and the plants that must turn them RED

* **I1 0/1 twin** — the averaged engine on a 0/1 target path reproduces
  `step_paper` (equity per bar, trades, held, pending) to 1e-12 relative on
  every real cell's cited-point path. Plant: the averaged engine charges entry
  as (1 − c) rather than 1/(1 + c).
* **I2 T-R1** — every buy fills at close × (1 + c), every sell at
  close × (1 − c), and the executed equity never exceeds the same path traded
  free of cost. Plant: drift rebalanced for free.
* **I3 object parity** — T0's station signal on a real cell equals
  `station_doors.build`'s p̄ on the same series, bar for bar. Plant: T0 rounds
  p̄ to the nearest member.
* **I4 member drift refused** — a member set or weighting that no longer
  matches the frozen copy is a ParityDefect; a station pass whose record names
  members the family grid cannot reproduce is held by name. Plant: the freeze
  compares only the family.
* **I5 restatement** — D2 holds on every order and leaves a q = 1 order
  unchanged. Plant: the flat part is added at deployed-notional bps.
* **I6 intake** — a station pass is admitted carrying its judged object; a
  candidate pass is admitted exactly as before. Plant: the intake drops the
  judged object.
* **I7 replays** — the three replays read a station strategy's p̄, never its
  point; `_rule_signals` refuses a station spec rather than rounding it.
  Plant: held_book replays the cited point.
* **I8 determinism** — the gate run twice reads identically.

Seeds: fixed 20261022; fresh, the run day.
