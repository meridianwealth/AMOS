# R-CL476 — which fill a creation verdict stands on

*Session adaptive-apex-oneclick-prod-f7, 2026-11-02. Cluster
F01-JUDGE-VALIDATION-SET, row CL-476 ("Needs a ruling" YES). Companion: CL-479
(F28, the live equity order session), measured by prod-7a. The gate is
`scripts/mc_cl476_fill_convention.py`. Its pre-registration and both runs are
under `artifacts/mc_cl476_fill_convention/`. The mechanism is
`adaptive_apex/research/fill_convention.py`, and its tests are
`tests/test_fill_convention.py`.*

## 1. Route (R4)

The defect claim, with its file and quote. `scripts/run_specifications.py`
`single_returns` reads *"held = positions[t].get(i - 1, 0)"* and then
*"r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0"*. So a position
decided on close i-1 earns from close i-1: the fill is AT the close the rule
read. `adaptive_apex/testing/t1_paper.py` `step_paper` reads *"execute
yesterday's decision at TODAY's close, worsened"*. No key of a
`bg_passes.jsonl` row names a fill: the 41 keys of the newest row were read
on 2026-11-02.

- Step 1 (our own data) answered the row's FX figures and RESTATED them
  (§5.2).
- Step 2 (docstrings) confirmed both engines' own words.
- Step 3 (provenance and scope) found T-R1: the twin's delay is RATIFIED
  structure, *"Three pessimisms, none a parameter: ONE BAR OF DELAY always"*
  (ledger line 24332, ratified at 24063).
- Step 4 (who consumes the value): every T0 intake reads a pass whose
  convention nothing states.
- The claim SURVIVES. No step explained the absence of a declared
  convention.

## 2. Differential

1. **The gap is a missing RECORD.** The engines are each right for their own
   purpose, and only the declaration is absent.
2. **The gap is a WRONG CONVENTION.** The judge credits an edge no live fill
   can reach.

What separates them is whether the same-close fill admits strategies that are
not executable. If it does not, (1) alone holds. The simulation (§6) and the
literature (§4) separate them: it does, by mechanism, on session venues. So
**both** hold. (1) is engineering's. (2) is a ruling on what a pass means.

## 3. Gap (R3)

Missing: a declared fill on every verdict, and any reading of how a verdict
moves under an executable fill.

What the system does today in its absence: a pass is judged at the same
close, paper-traded at the next close, and would be live-traded minutes after
the close (continuous venues) or at the next open (session venues, CL-479).
A reader of a pass cannot tell which of the three was tested.

What the mechanism does that no check requires: it attributes every OLDER
judged row from code history (`JUDGE_FILL_SINCE`, `f530a04f`, 2026-08-25:
`git log -L` on the two fill lines returns one commit). It also REFUSES a
next-open price wherever a series' open column is on another clock
(`open_clock`).

## 4. Classification

| part | class |
|---|---|
| declaring each engine's convention; recording it, and the convention sensitivity, on new judged rows (`gates: False`) | not a HALT class: a record that selects nothing (the F29 / F01-selection precedent) |
| changing the judge's fill | **HALT, a new number in a decision path.** It re-judges what passes. Parked for the sitting |
| changing the twin's fill | **HALT, and it re-opens a RATIFIED ruling (T-R1)** |

## 5. Pre-mortem

*Assume that in a month the fix has failed. Why?*

- (a) The judge moved to next-open, and every FX "next open" was really a
  next close, because the vendor's FX open column is on another clock. Hence
  `open_clock` refuses those years.
- (b) A re-judge of the existing book read every holdout a second time,
  uncounted.
- (c) The convention was chosen by which passes survive it, which is
  hindsight.

Each is a break-test item in §8.

## 6. Research, graded

| Grade | Source | What it contributes |
|---|---|---|
| A | Lou, Polk & Skouras, *A tug of war: Overnight versus intraday expected returns*, JFE 134 (2019) 192-213, abstract (read from source) | *"profits are either earned entirely overnight (for reversal and a variety of momentum strategies) or entirely intraday"*. A next-open fill forfeits exactly the first overnight, which is where a reversal family earns. It decides why the convention moves the stretch family and not the trend families |
| A | Bogousslavsky & Muravyev, *Who trades at the close?*, JFM 66 (2023); working paper of 2020-12-03 read from source | *"closing prices ... often deviate from closing quote midpoints, but the deviations revert by half shortly after the close and fully overnight"* and *"the last midquote ... is more informationally efficient than the official closing price"*. A same-close fill on a reversal signal can buy a deviation that no pre-close signal could have seen |
| A, AND IT ARGUES THE OTHER WAY | the same paper | *"Our results do not imply that the closing auction is problematic. It might be the best trading ..."*. The auction is real liquidity (7.5% of 2018 volume), so a same-close fill IS executable for listed equities, by a market-on-close order on a signal formed before the cutoff. Same-close is not wrong in kind. It is wrong only when the signal needs the auction's own print |
| A | Lo & MacKinlay, *An econometric analysis of nonsynchronous trading*, J. Econometrics 1990, abstract | nontrading effects on *"the variance, autocorrelations, and cross-autocorrelations of returns"*. Close-to-close measurement manufactures serial structure. It shapes how far a close-to-close reversal is believed |
| A, CITED AND NOT QUOTED | Bessembinder & Chan, *Market efficiency and the returns to technical analysis*, FM 1998; Day & Wang, JEF 2002 | the one-day-lag and nonsynchronous-close literature on technical rules. The full text was unreachable (403). It shapes nothing |
| B (practitioner; sells books and courses) | E. Chan, *Beware of low frequency data*, blog, 2015-04-13 (read) | *"Historical data that is full of errors will generate fictitious profits for mean-reverting strategies"*. He recommends sending *"a market-on-close (MOC) or limit-on-close (LOC) order near the close"*. It shapes the MOC-pre option |
| B (our own peer session; not self-interested) | prod-c5, F04 (CL-473): an entry computed at the final close is not knowable at the 15:45 MOC cutoff on 11% of stretch_reversion entry days, 3.5% for rsi_reversion, 12-14% for the swing rules and about 35% for IBS (15-minute closes, eight US names) | the MOC-pre route's price for each family |
| B (our own peer session) | prod-7a, F28 (CL-479), `scripts/measure_cl479_order_session.py` (uncommitted): the five US passes over 2020-10..2026-10 at 30 bps. SAME / MOC_PRE / NEXT_OPEN: AMD breakout 0.836 / 0.870 / 0.771; AMD ma_cross 0.476 / 0.497 / 0.503; AIQUY 0.611 / 0.545 / 0.736; ATEYY 0.490 / 0.737 / 0.841; CHRW 0.642 / 0.664 / 0.696 | nothing moves by one standard error on the US trend and filter passes |
| C | the row's own external cites (dev.to *"Your backtest is lying"*, a Quantinsti thread) | named, not leaned on |

## 7. Measured on this tree (derived from data, 2026-11-02)

### 7.1 The FX open column is on another clock, and it restates the row's FX next-open figures

On `CHFSGD_FOREX_ohlcv.csv` and `CHFZAR_FOREX_ohlcv.csv`, per calendar year,
sd(log open[i+1]/close[i]) / sd(close-to-close) reads **0.97 to 1.01 in every
year 2011-2026**: a full day's move, on a market that never closes.
sd(log open[i]/close[i]), the same row, reads **0.03 to 0.24**. So from 2011
the vendor's open is, to within noise, the same row's close. That is CL-410's
day-late close appearing in the open column. 2003-2010 read 0.13 to 0.74
(MIXED). `BTC-USD_CC_ohlcv.csv` reads 0.00 to 0.11 in every year, as a
continuous venue should.

**So the row's "CHFSGD next-open 0.27" is a next-close fill in true time**,
which is why it sits beside next-close 0.25. `open_clock` refuses every
misaligned year (`OPEN_ALIGNED_MAX` 0.25, derived from the empty gap between
the two populations above). No decision path reads the FX open column today:
the judge's rules read (date, close) only. That is why this is a new fault
(LEFTOVERS) and not a live defect.

### 7.2 Continuous venues: a real live latency keeps the edge; the twin's next close does not

`hourly_leg`: decisions built from the 1h cache at the ruled FX close (17:00
New York, `series/fx_day`), filled 0 / 1 / 4 / 24 hours later. Full window
from 2021-11 (the 1h cache starts 2020-10, warm-up 252). Annualised Sharpe:

| pass | turns | +0h | +1h | +4h | +24h |
|---|---|---|---|---|---|
| CHFZAR stretch S-BG-7685 | 58 | 1.020 | 0.955 | 0.751 | 0.363 |
| CHFSGD stretch S-BG-7669 | 46 | 0.156 | -0.114 | 0.338 | 0.090 |
| MXNZAR stretch S-BG-7900 (VOID series, CL-308) | 41 | 0.232 | 0.286 | -0.001 | 0.251 |
| MXNZAR stoch_rsi S-BG-7903 | 96 | 0.128 | 0.325 | 0.147 | -0.032 |

**Small N per cell: 41 to 96 turns.** CHFZAR's monotone decay is the only
reading clear of noise, and the decision does not rest on these.

### 7.3 Every frozen non-hold strategy, on its holdout (run 2's live leg)

These use the judge's own rule functions, costs a priori at 30 bps a round
trip for equities and 5 bps for fx, and a holdout of the last quarter.
Shift is in standard errors (Lo 2002, iid).

- **ROBUST: AMD breakout and ma_cross, AIQUY, ATEYY, CHRW.** next_open moves
  -0.27 to +0.89.
- **ROBUST: ABBN, 009150.KO, DPLM, MCK, CHFZAR, MXNZAR stoch_rsi.** next_close
  moves -0.23 to +0.71.
- **Near the line: CHFSGD stretch -0.90 and PSO stretch -0.90** (next_close).
- **SENSITIVE: MXNZAR stretch -1.68**, on a VOID series.

Next-open is unpriceable without an ohlcv file (PSO, MCK, ABBN, 009150.KO,
DPLM), and on the FX crosses' refused clock.

*This live leg is a diagnostic read of holdouts already read at judgement.
It selects nothing and changes no verdict (§8).*

## 8. Simulation (`scripts/mc_cl476_fill_convention.py`, run 2, GREEN)

**The setup.** 4 seeds (3 fixed, 1 fresh), 100 worlds a cell, an hourly
latent price and daily decisions. Truth is the venue-executable fill's
Sharpe on a 200,000-day reference run, never assumed. I1-I7 hold on every
seed, and 5 of 5 plants go RED. Two pre-registered amendments are dated in
the pre-registration: the first after calibration, the second after run 1's
live leg exposed a defect in `sensitivity` itself (§10).

Pass rates (seed 20261102):

| world, venue (truth) | J-SAME (the judge) | J-NEXT-CLOSE (the twin) | J-EXEC |
|---|---|---|---|
| fast reversion, session (NONE) | **0.99** | 0.00 | 0.00 |
| fast reversion, continuous (EDGE) | 0.99 | **0.00** | 0.84 |
| close noise, power level (NONE) | **0.95** | 0.00 | 0.01-0.05 |
| slow reversion (EDGE) | 0.97-0.99 | 0.83-0.92 | 0.89-0.97 |
| trend (EDGE) | 0.78-0.87 | 0.78-0.85 | 0.77-0.86 |
| null (NONE) | 0.01-0.03 | 0.00-0.02 | 0.00-0.03 |

**The fallback rule** was fixed before the runs. Where the executable fill
cannot be priced, NEXT_CLOSE has the lower total error on both venue classes
on all four seeds, beyond twice the Monte Carlo standard error: continuous
0.44 vs 0.58, session 0.13-0.17 vs 0.59-0.73. **Its stated price:** on
continuous venues it passes 0% of a fast-reversion edge that is executable.

**Scenario check against the literature.** The worlds carry Lou-Polk-Skouras's
overnight reversal (W-REV-FAST, session) and Bogousslavsky-Muravyev's
reverting close deviation (W-CLOSE-NOISE). The literature also covers one
scenario the gate does NOT simulate: a closing-auction order on a pre-close
signal (MOC-pre). It is measured instead by prod-7a and prod-c5 (§6), and it
is CL-479's.

## 9. Break test (before any adoption)

- **Reused holdout.** Re-judging the existing passes under a new convention
  is a new read of each holdout. It must be counted under CL-140's
  discipline, or the convention applies to NEW judgements only. Recommended:
  new judgements only.
- **Hindsight labels.** The recommendation rests on executability (the
  simulation's truth and the A literature), never on which live passes
  survive. §7.3 is reported after the recommendation was formed from §8.
- **Small N per cell.** The FX hourly cells (41 to 96 turns) and the live
  holdout standard errors (0.3-0.5 annualised) decide nothing.
- **Uncounted trials.** One convention applied estate-wide by rule is not a
  parameter searched per cell, and adds no trials. The meta-choice among
  three conventions was pre-registered.
- **Cost differences.** Costs are held equal across conventions. Real
  opening- and closing-auction costs differ from the continuous spread, and
  `cost_registry` has no auction schedule. A LIMIT, named.
- **A settled ruling it re-opens.** T-R1 (the twin's one bar of delay,
  ratified), so moving the twin is a T-R1 amendment and never this build's
  act. R-CL473-2 (prod-c5's IBS refusal) waits on this ruling, and addendum
  768's FX day is used as ruled.
- **An existing module it duplicates.** `capability_inventory --check "fill
  convention"` names `scripts/mc_bar_latency_edge.py` (a 2026-10-08
  break-test, not a module; its bounce result agrees, §10) and prod-7a's
  uncommitted measurement. Nothing in `adaptive_apex/` replays a rule under
  a declared fill. `runtime/execution_delay.py` measures LIVE fills and is
  not duplicated.

## 10. What running found that reading did not

- **`sensitivity` was false on its first live run.** It intersected dates
  across conventions, and a next-open fill voided on HELD bars cut the window
  to the flat bars: all three conventions read -2.91 on the FX crosses. Fixed
  (an unpriced convention is ABSENT with its count), planted (`P-shrink`, I7,
  and a unit plant) and re-run. Drill step skipped: 13's "check it misses no
  scenario", because the simulated fills were never None on a held bar.
- **The first pre-registration's reference run could not separate its own
  truth lines**, because its standard error of 0.11 exceeded the 0.10 NONE
  line. Amendment 1.
- **At a realistic close-noise level, a fictitious close-noise edge rarely
  passes at daily bars.** This agrees with
  `artifacts/data_requirements_2026-10-08/bar_latency_mc.json` (stretch false
  passes 0.02-0.08 at 1440-minute bars). The close-noise row in §8 is a POWER
  level, and the recommendation rests on the fast-reversion rows, which are
  not.

**Agreement:** the three legs agree.

- The simulation shows a same-close judge admitting an edge that a session
  venue's live fill cannot reach (0.99 vs 0.00), and a next-close twin
  killing one a continuous venue's fill can (0.00 vs 0.84).
- The A literature says where such edges live: reversal profits overnight
  (LPS), and close prints that revert (B-M).
- Our own data says the US trend and filter passes do not care (prod-7a; the
  live leg), while the reversion family sits near the line (CHFSGD and PSO
  -0.9 se) or depends on a series the estate already voids (MXNZAR).

**Where they disagree is the finding, twice:**

- The row's FX next-open figures are a clock artefact (§7.1), not a
  measurement of an open fill.
- The literature's best same-close route, MOC on a pre-close signal, is
  executable for listed equities, so "never same-close" is too strong. The
  estate's live path simply does not do it today (CL-479).

## 11. Recommendation for the ruling (Hussain's; routed through amos-assistant)

**Options:**

1. The judge prices each decision at its venue's EXECUTABLE fill:
   - continuous venues: close plus the measured live latency, from finer
     bars;
   - session venues: the next open, or MOC-pre if CL-479 rules it;
   - where the series cannot price it: next close, by the pre-registered
     fallback.

   The twin stays at T-R1's next close: pessimism kept, the gap recorded on
   every row. New judgements only.
2. Both engines at the executable fill. This amends T-R1.
3. Both at next close (T-R1 extended to the judge). Simplest and most
   conservative. Its measured price is that it passes 0% of an executable
   continuous fast-reversion edge.
4. Keep same-close and only record it. Its measured price is that it passes
   0.99 of an unexecutable session fast-reversion edge.

**Recommendation: (1)**, forward-only.

**Break-tested:** yes, §9. **Known gap:** auction costs are not registered,
and MOC-pre is not simulated here.

## 12. LEFTOVERS

- The vendor FX daily OPEN column is on another clock from the close since
  2011, and no reader validates it outside this module. Logged through the
  door (the addendum carries the id).
- Opening- and closing-auction costs are unregistered — LIMIT — `cost_registry`
  has no auction schedule. A fill convention's cost difference is held equal
  in this research, by design.
- The twin's fill — LIMIT — T-R1 is ratified, so moving it is option (2) of
  the ruling, never this build.

*Dated note, 2026-11-02, after the ruling. The first bullet above is CL-487
(F14, door commits 47e256b in the vault and f2d9b22 in the repo). The
LEFTOVERS block that governs the BUILD is in §13.6.*

## 13. The ruling and the build (2026-11-02)

**Ruled.** CL-476 RULED by Hussain, *"yes"*, option (1), R-CL476-1, ledger
addendum 1019. The judge prices each decision at the venue-executable fill:
FX and crypto at the close plus the measured delay, exchange-listed
equities at the next open, and the next close wherever a series cannot price
that fill. The twin stays at T-R1. New judgements only.

### 13.1 What was built, and how it differs from what was simulated

Runs 1 and 2 scored a whole series at one convention, and DATED each return
by the decision (`convention_returns`). The build makes two choices that the
research primitive did not. Both were therefore re-measured on the shipped
path (§13.3), never assumed.

1. **Bar by bar, not series by series.** Each decision's fill is the venue's
   own where the series can price it, and the next close where it cannot
   (`fill_convention.FillPlan`, `plan_fills`). A per-SERIES fallback would
   make the venue branch dead: no long daily series has opens or hourly
   bars over its whole span (the vendor's 1h files start 2020-10, and most
   OHLCV files ended 2026-09-01 when this was written, fault CL-259's
   record).
2. **Dated by the market bar, not the decision.** The position decided two
   bars back holds from the previous close to the fill, inside this bar. The
   position decided one bar back holds from the fill to this close. A turn
   is charged on the bar its fill lies in (`fill_convention.earned`). Every
   reader that JOINS by date (the regime-label filter, g4 against the held
   book, the cross-rule pool, the holdout boundary) therefore still pairs
   one market day with one market day. A decision-dated stream would file
   tomorrow's move under today's date.

**Why a mix is safe.** A decision's fill always lies in the bar after it: an
open, a close plus a delay shorter than the bar, or the next close. The
fills are therefore in time order, and any mix of them is a real execution
path. Its P&L telescopes, so the doors' returns and the kill criteria's
trades book the same total (the test
`test_the_plans_pnl_telescopes_onto_its_trades_and_nothing_is_earned_at_a_seam`).

**The telescope is NOT a causality check.** Running its first planted twin
showed this: a plan that takes each fill from the bar AFTER the one it must
lie in still telescopes, because the identity holds for ANY fill sequence.
The causality check is a separate one. Every price after bar K is moved,
and the returns up to K must not change
(`test_a_plans_returns_up_to_a_bar_never_read_a_price_after_it`). Its plant
goes red (`test_red_plant_a_fill_from_outside_its_bar_reads_the_future`), and
the gate carries it as I10 with the plant P-peek.

### 13.2 The wiring

- **`scripts/run_specifications.py`.** `single_returns(..., fills=)` and
  `trades_for(..., fill_path=)`. Without either argument, the bytes and
  behaviour are those before the ruling: the screen and the pilot read them.
- **`adaptive_apex/research/station_doors.py`.** `build(..., fills=)`,
  `priced`, and the plateau neighbours re-priced with the same split, plus
  `timing_tuples(..., fill_path=)`. `spec_ensemble.ensemble` is called
  UNCHANGED: `tests/test_f12_station.py` pins its parameter set as having no
  performance knob. The first draft added a `split` argument there, that test
  went red, and R3 forbids changing the check, so the station's returns are
  re-priced after the ensemble decides its p-bar path.
- **`scripts/loop_background.py`.**
  - `_judge_fill_plan` builds the plan per cell and never raises.
  - Session venues: opens come from the OHLCV file through the data door,
    put on the series' scale by the day's close ratio. Under `--continuous`
    a stale file is refreshed through the fetch memory.
  - Continuous venues: the delay is read from `execution_delay`'s own record,
    and only where it BOUNDS both legs. With a bound, the price is the first
    1h close at or after the series-clock close plus that delay.
  - `judge_survivor(fill_plan=)` hands the plan to every return it reads: the
    sweep variants, the station, the gross stream, the timing pairs, and the
    kill criteria on the fill path. The cross-rule door's buy-and-hold leg
    stays close to close. `cross_rule_pool(fill_plan=)` prices the other rules
    at the same plan. Under a plan with executable intraday fills, g4's hourly
    split is refused by name.
  - Every judged row carries `fill_convention`: the plan, its counts and
    reasons, and the twin gap. `gates` is False.
- **`scripts/run_presample_rejudge.py`.** A counted pre-sample look is a new
  judgement, so it is priced at the plan.

### 13.3 Amendment 3: the shipped path, measured (`run_a3.json`, GREEN)

The amendment was pre-registered before the run (sha1 90e25be4). It ran 4
seeds with 100 worlds a cell. I1 to I10 held on every seed, and 6 of 6
plants read RED.

- **I8, the shipped path against the research judge.** J-PLAN (through
  `single_returns` with a `plan_fills` plan) and J-EXEC disagree on 1 to 8
  of 500 cells per venue (line 0.05). They differ only in the date a return
  is filed under and the bar a turn's cost lands on.
- **I9, a seam against a false edge.** J-PLAN-MIX false-passes 1 of 200
  NONE worlds on continuous and 0 of 300 on session (seed 20261102).
- **I10, causality.** 30 of 30 checked cells are causal on every seed.
  P-peek breaks it.
- **Measured: the price of the fallback.** On continuous fast reversion
  (truth EDGE), J-PLAN passes 0.83 of worlds. J-PLAN-MIX passes 0.17: half the
  window at the next close loses most of an edge that only a fast fill
  captures. Run 2 had read 0.00 for the whole series at the next close.

### 13.4 The real judge, smoke on 2026-11-02 (scratch stores, not a record)

The real `judge_survivor` ran on cached cells, with and without the plan.

- **AMD.US.** Priced at the next open on 9,275 of 9,275 bars, the OHLCV file
  reaching 2026-10-30.
- **CHFZAR.FOREX and BTC-USD.CC.** All bars fell back to the next close,
  named as "execution delay not measured". The order journal holds no fill
  (`data/live/execution_delay.json`: both venues WAITS_ON_EXECUTION).
- **CHFZAR stretch reversion.** PASS at the same close and FAIL under the
  plan. The holdout Sharpe is nearly unchanged (0.67 to 0.65). The kill
  criteria read the development trades on the fill path, and KC1 falls from
  2.65 to 0.83: the fast-reversion mechanism of §8, on a real cross.

**Until `execution_delay` bounds both legs, every FX and crypto judgement is
a next-close judgement.** Run 2 measured that this fallback passes 0% of an
executable continuous fast-reversion edge. That is the ruled fallback's
measured price, and the forward-only ruling leaves the held passes as they
are.

### 13.5 What did not change

- **The criterion.** Which passes survive is untouched. The doors, the
  thresholds and the SPA are as before. Only the price a decision is scored
  at changed (ruling (vii)).
- **The paper twin.** It stays at T-R1. No holdout is re-read.
- **Callers that reproduce PAST verdicts.** `counterfactual_cost_rejudge`, the
  plant scripts and the earlier gates call the judge without a plan. They
  reproduce a verdict at the convention it was judged under, and their rows
  say so (`plan.reason` NOT_PLANNED).

### 13.6 LEFTOVERS (the build's; tagged per addendum 700)

- **Auction fill costs** are not in the registry. An equity's next-open fill
  is priced at the registered spread — `LIMIT — a measurement before any auction-specific cost, by the session that proposes it`
- **The FX hourly latency sample** is small (41 to 96 turns) and decides
  nothing alone — `LIMIT — the convention rests on executability, and the latency figure is re-read as the 1h series grows`
- **Market-on-close from a pre-close signal** is unbuilt and unmeasured — `RULING CL-479`
- **Continuous venues** are judged at the next close on every bar until the
  order journal bounds both delay legs — `LIMIT — measured price in 13.3 and 13.4, the venue branch prices itself once execution_delay bounds the delay`
- **The sweep screen and the pilot** still read the same close — `LIMIT — by design, an optimistic screen can only send the judge more candidates (run 2)`
- **Reproductions of past verdicts** call the judge without a plan — `LIMIT — a past verdict is reproduced at the convention it was judged under, and its row says so`
- **The vendor FX daily open** is on another clock from the close — `CL-487`
