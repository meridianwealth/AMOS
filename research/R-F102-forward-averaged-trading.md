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

## 1. Route (R4) and what exists

1. *Our own data.* `data/loop_state/bg_passes.jsonl`: 23 passes, newest
   2026-10-02, none carrying a station — the hold has withheld nothing yet.
2. *The failing thing's docstring.* `forward_holds.AVERAGED_HOLD`'s own note
   names CL-348 as the condition that lifts it.
3. *Provenance and scope.* `t0_parity._rule_signals` is the 0/1 choke point:
   T1, `held_book` and `forward_edge_check` all read it.
   `kill_criteria.build_exposure_curve` already computes a FRACTIONAL curve —
   the existing module checked for duplication — and is a JUDGING curve: it
   re-weights drift for free, which T-R1 forbids in a paper engine. It is used
   here as the reference, not copied.
4. *Who consumes.* A read-only sweep of every reader of `t1_state`, the trade
   telemetry, the T0 signal and the registry: nothing raises except one; the
   silent errors are T2's restatement in deployed-notional bps on a partial
   order, the maturity count in `prospecting/boundary_learning.py`, the
   planned-years text in `scripts/t2_live_run.py`, the position display in
   `reporting/l_emitter.py`; `scripts/t0_rebase.py`'s int-only argument is the
   one reader that would raise.
5. *The store of what happened.* `data/tester/registry.jsonl` rows are written
   by `intake.admit` from `asdict`; nothing constructs a strategy from a row.
6. *The ledger.* Addendum 814 (the rulings); 843 (F12, CL-348 logged).

## 2. The literature, graded

| Grade | Source | What it says | Shapes |
|---|---|---|---|
| A | Perold & Sharpe, "Dynamic Strategies for Asset Allocation", *FAJ* 1988 (abstract read) | constant-mix and buy-and-hold have different payoff shapes | a fractional position held as units is not the constant-mix stream creation scores; E2 measures the gap |
| A | Guasoni & Muhle-Karbe, "Portfolio Choice with Transaction Costs: a User's Guide" (2013), summarising Constantinides 1986 and Davis & Norman 1990 | under proportional costs the optimal policy has a no-trade region | AGAINST scheme (a), which trades every bar |
| A | Garleanu & Pedersen, *J. Finance* 68(6) 2013 | proportional or fixed costs give "periods of no trading" | FOR trading only at changes, (b) or (c) |
| A | Novy-Marx & Velikov, *RFS* 29(1) 2016 | a buy/hold spread is the most effective cost reduction; turnover is the cost unit | FOR holding units between changes; half the summed change in p-bar as the cost unit |
| A | Christensen, Irle & Ludwig 2017 (read in full); Morton & Pliska 1995 and Korn 1998 (abstracts) | with a fixed cost per order, trade only when the weight leaves a band, then to a point inside it | the flat-fee finding (section 3, E1 and E3) is theirs; buffering is Hussain's, not a build default |
| A | Bailey & Lopez de Prado 2012 (MinTRL); Lo 2002 | the track-record unit is the return observation, with a serial-correlation correction | D3: the sizer's unit (returns) stands |
| A | DeMiguel et al., *RFS* 2020 | netting cancels trades across strategies | E5 measures it here: 0.16%, negligible for variants of one rule |
| B | Carver, *Systematic Trading* (2015) and his blog (he sells the book) | a 10% buffer; a minimum economic order; with one or two contracts a binary position beats a fractional one | AGAINST fractional sizing at small notional — E3's break-even is that point, measured |
| A | Yang 2004; Levine & Pedersen, *FAJ* 2016 (the argument against) | combining can degrade; one MA variant had significant negative alpha | the object is RULED (814); not re-opened, recorded as the argument against |

Davis & Norman, Constantinides and Leland in full text, Timmermann's
forecast-combination chapter and Baltas & Kosowski were CITED AND NOT QUOTED
and shape nothing. Every quote the graded report relied on was read from
extracted text.

## 3. Measured on this tree — `scripts/mc_f102_averaged_trading.py --run-on 2026-10-22`

110 real cells, none skipped; record `artifacts/mc_f102_averaged_trading_2026-10-22.json`.

* **I1 to I7 hold on every cell.** I1's worst relative gap is 7.7e-14 (bound
  1e-12); I2 against the independent scheme (b) is exactly 0.0. `--twice` is
  identical (I8), record `artifacts/mc_f102_averaged_trading_2026-10-22_twice.json`.
* **E1, by its pre-registered rule: nothing is adopted.** Cells passing:
  (a) 29, (b) 46, (c) 46 of 110; median TE (b) 0.25%, (c) 0.28%, (a) 0.29%;
  median shortfall (b) -0.73% a year, (c) -0.76%, (a) -2.72%; orders a year
  (b) 27, (c) 27, (a) 93. (b) is best on every statistic and still fails the rule.
* **Why — a post-hoc diagnostic, not a decision input**
  (`artifacts/mc_f102_averaged_trading_2026-10-22_e1_diagnostic.json`): with
  the per-order flat fee removed, (a) 108, (b) 104 and (c) 103 of 110 pass and
  every median shortfall is about zero. The rule fails ENTIRELY on the USD
  2.00 minimum per order that creation's stream never charges — a fault in the
  stream, logged (section 7), not in the scheme.
* **E2:** the stream is biased by the rule on 61 of 110 cells (median +10.5 bp
  a year; BTC +201, AMD +132, SPY +10, XAUUSD +7, EURUSD +3) — the
  half p-bar (1 - p-bar) sigma squared term, where volatility is. Logged.
* **E3:** of 88 flat-fee cells, 47 show no net advantage for the station over
  the cited point; the 40 that do break even at a median USD 4,675 of notional
  (IQR 1,184 to 18,723) against the USD 5,000 creation notional.
* **E4:** one year of zero-edge paths: a median 28 orders against 3.5
  round-trip equivalents and 3.5 episodes; 30 orders are reached in 49.1% of
  worlds, 30 round-trip equivalents in 7.3%.
* **E5:** netting saves a median 0.16% of member turnover; 8,584 bars carry
  opposite-direction member turns.

## 4. Plants (seven, each run on the 110 cells)

| Plant | RED on |
|---|---|
| `--plant-entry-charge-form` | I1 (98 cells), I2 (99) |
| `--plant-optimistic-fill` | I1 (98), I2 (99) |
| `--plant-t0-rounds` | I3 (94), I2 (94) |
| `--plant-freeze-family-only` | I4 |
| `--plant-restate-deployed-bps` | I5 |
| `--plant-forward-params-point` | I6 |
| `--plant-held-book-point` | I7 (99) |

The clean twin is GREEN on the same cells and seed. Records
`artifacts/mc_f102_averaged_trading_2026-10-22.planted-*.json`.

## 5. Rulings the build self-resolved — PROVISIONAL, routed to amos-assistant

* **R-F102-1** — the execution scheme is (b): units held between changes of
  p-bar, the book traded to p-bar times equity at a change. Pre-registered
  D1's rule adopted NOTHING; (b) is built because the forward stage must trade
  the object, (b) is best on every E1 statistic, and the diagnostic puts the
  rule's failure on the flat fee the creation stream omits. Alternatives:
  (a) re-weight every bar (3.4 times the orders, worst under flat fees);
  (c) the increment only (ties (b) on passes, higher TE). Break test: I1, I2,
  E1 and the diagnostic.
* **R-F102-2** — a partial order is restated at its own size: the flat
  per-order term divided by qty, the impact term at full size. Break test: I5
  and its plant; a q = 1 order is unchanged.
* **R-F102-3** — the replays' trade statistics for a station are EPISODES
  (p-bar leaves zero and returns), and the edge check's trade rate is
  round-trip equivalents, half the summed change in p-bar — both exactly the
  existing figures on a 0/1 rule. Break test: I7 and its plant; the existing
  suites of `held_book`, `forward_edge_check` and `measure_strategy_metrics`
  unchanged.
* **R-F102-4** — `boundary_learning`'s maturity floor counts FULL-UNIT fills,
  the sum of qty, identical on a 0/1 rule. Break test: E4 (orders reach 30 in
  49% of zero-edge worlds against 7% for round-trip equivalents); its 54
  existing tests pass.

## 6. Agreement

**Agreement:** the three legs agree on the object and the scheme, and
disagree about the creation stream. The vault (814) rules ONE averaged
position with fees on its changes; the code now carries exactly that object
from intake to T2 (I3, I6); the literature (A) says trade only at changes and
hold units between them, which is (b). Where they DISAGREE is the creation
judge's stream: the literature's fixed-cost and constant-mix results (A) say
the ruled stream omits the per-order minimum and misstates the return of a
fraction, and this gate measured both (E1 with its diagnostic, E2, E3). That
is an assumption of the ruled formula written for a 0/1 world, where both
terms vanish — not a defect of the forward build — and it is logged for
Hussain rather than resolved here.

## 7. Leftovers (every line tagged)

- the station's linear cost undercharges partial steps on flat-fee venues — logged through the door into F12-ENSEMBLE-STATION, Needs a ruling YES `LIMIT — new fault, a ruling`
- the station's log-return stream misstates a fractional position's return — logged through the door into F12-ENSEMBLE-STATION, Needs a ruling YES `LIMIT — new fault, a ruling`
- `reporting/l_emitter.py` `_positions` shows any held fraction as "1 paper unit"; the file is held whole by prod-8a (F100) `LIMIT — a peer's held file, display only`
- T2's planned-years text holds for a 0/1 rule only; marked in place, not re-planned `LIMIT — a power plan, no gate reads it`
- `health/monitors.py`'s held share counts any p-bar above zero as held, which is correct for a share of time in the market `LIMIT — no change owed`
