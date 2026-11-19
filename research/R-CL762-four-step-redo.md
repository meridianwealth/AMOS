# R-CL762 four-step redo — the delay dial's asks (R-CL762-1/2/3), SENT BACK

Session A5, worktree wt-A5, 2026-11-19. Sent back by Hussain through amos-assistant: *"hold and send
both back yes"*. The asks did not follow the four steps:
- there were no separate step 1-3 commits;
- the pre-registration 301ccc55 carried the module it evaluates, so code came before the pre-registration;
- P1's recommendation came from the simulation's fallback, not from step 3.

His "recommendation taken" on R-CL762-1 is HELD, not recorded. The built code (5e4da2a3) stays, and is
read by no verdict. Each step below is its own commit. The first attempt's record is
`research/R-CL762-delay-sweep.md`, and it is not rewritten.

The three asks:
- **R-CL762-1:** which reading of the delay curve the F28 delay dial records.
- **R-CL762-2:** the sweep length K.
- **R-CL762-3:** what an edge that outlasts the sweep records: K as a censored lower bound, or None.

## Step 1 — break EVERY option alone, on our stores

**The stores.** These are the live tree's, read-only:
- `data/tester/t0_frozen.jsonl`: the 14 frozen T1 timing strategies. The buy_and_hold legs are excluded.
- `data/cache/<sym>_daily.csv`: read through `market_data._split_adjusted`.
- `data/forward/telemetry.jsonl`: the decay monitor's intake.

**Method.** The script is `research/R-CL762-step1-break.py`, committed with this step.
- The judge's own walk (`rs.SINGLE`, `_StepView`).
- The judge's development boundary (`holdout.boundary_for_dated`).
- The shipped curve (`delay_sweep.curve`).
- The registry's all-in round trip (`cell_cost.registry_cost`, as of 2026-11-19), which is the cost the
  judge charges.

### 1.0 Two facts about the consumer, read before any option

**F1: every REAL telemetry row reads `observed_delay_bars` 1.0.** There are 427 of them, across 13
strategies, with source `tester.T1`. One PLACEHOLDER row reads 2.0.
- The T1 paper twin fills one bar late BY CONSTRUCTION: `testing/t1_paper.py`, `execution_delay_bars=1.0`.
- The delay is measured from the signal close (`connectors/venue_telemetry.py`: *"delay = fill time minus
  signal time, converted to bars"*). That is the dial's own zero point, where k = 0 is the close the rule
  read.

So under `forward_feedback.attribute` (`if observed >= limit` → *"delay crossed"*), **any dial at or below
1.0 reads "delay crossed" on every T1 row where cost has not crossed first.** Every such row then routes to
"execution pipeline latency review" for a delay that is the twin's own design.

**F2: none of the 13 strategies whose telemetry flows has an F28 dial today.** Their pass rows predate the
build. So the choice below decides what NEW passes carry into T1. No current attribution moves.

### 1.1 The measured curves (development window, bps per round trip, registry cost)

| Strategy | Cost | Trips | c0 | c1 | se0 | point | isotonic | lower band | upper band | sustained | Median hold | HAC/iid |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AMD breakout | 13.9 | 142 | 303 | 238 | 138 | — | — | — | — | — | 15 | 1.07 |
| AMD ma_cross | 13.9 | 85 | 422 | 393 | 251 | — | — | 3.86 | — | — | 5 | 1.04 |
| ABBN ma_cross | 25.2 | 68 | 317 | 303 | 149 | — | — | — | — | — | 7 | 1.11 |
| CHFSGD stretch | 19.6 | 111 | 56 | 40 | 24 | — | — | **0.72** | — | — | 11 | 0.81 |
| CHFZAR stretch | 12.3 | 103 | 131 | 106 | 35 | — | — | 5.30 | — | — | 9 | 0.91 |
| MXNZAR stretch | 17.0 | 59 | 878 | 362 | 173 | — | — | 2.41 | — | — | 9 | 1.05 |
| MXNZAR stoch_rsi | 17.0 | 131 | 380 | 156 | 135 | 3.28 | 7.91 | 1.23 | — | — | 13 | 0.36 |
| 009150 breakout | 88.0 | 114 | 303 | 290 | 120 | — | — | — | — | — | 16 | 1.07 |
| AIQUY divergence | 21.4 | 81 | 234 | 143 | 68 | — | — | 2.25 | — | — | 7 | 0.88 |
| ATEYY macd | 61.0 | 178 | 147 | 108 | 72 | 8.44 | 8.44 | **0.36** | — | 9.0 | 11 | 0.91 |
| CHRW rsi_reversion | 21.2 | 65 | 548 | 533 | 152 | — | — | — | — | — | 25 | 0.65 |
| DPLM ma_crossover | 83.8 | 17 | 2273 | 2169 | 639 | — | — | — | — | — | 221 | 0.89 |
| MCK stoch_rsi | 23.6 | 264 | 100 | 85 | 47 | 6.55 | 6.55 | 4.88 | — | 7.0 | 13 | 0.91 |
| PSO stretch | 30.0 | 117 | 155 | 90 | 80 | — | — | **0.70** | — | — | 11 | 0.70 |

"—" means censored: the dial never met the cost within K = 10. HAC/iid is the Newey-West variance of the
on-position return sum at lag = median hold, over the iid variance.

### 1.2 Each option, broken alone

**O1 `lower_band_crossing` (capture less 1 iid se; the first attempt's P1).**
- **BREAKS on F1:** 3 of 14 dials fall at or below 1.0 bar (CHFSGD 0.72, PSO 0.70, ATEYY 0.36). Each
  would read "delay crossed" on EVERY T1 telemetry row, because the twin's 1-bar fill is by design.
- **The dial is unstable.** Between the first and second halves of the development window it moves by a
  median of 3.0 bars, and by 2 bars or more on 7 of 14.
- **The dial measures the band, not the edge.** ATEYY's point crossing is 8.4 bars, but its band crossing
  is 0.36. Its c0 less one se (147 - 72 = 75) clears the 61 bps cost only narrowly, and c1 less one se
  does not. So where the edge sits within about one se of cost, the dial is a function of the standard
  error.
- **Verdict: BROKEN, cannot be made honest as a limit `attribute` compares against.** A one-se lower band
  reads "edge may be gone", and `attribute` reads the dial as "edge IS gone past here".

**O2 `first_point_crossing` (the raw curve's first meeting with the cost, interpolated).**
- No dial falls at or below 1.0, so F1 holds.
- 11 of 14 are censored at K = 10.
- Split halves move by a median of 1.56 bars, and by 2 or more on 7 of 14.
- **It breaks on non-monotone noise:** MXNZAR stoch_rsi crosses at 3.28 and recovers. Its curve is
  380, 156, ... with a dip under cost at k = 3 and 4, then back above.
- Verdict: honest in direction and noisy in place.

**O3 `isotonic_crossing` (the weighted non-increasing fit's first meeting).**
- No dial falls at or below 1.0.
- 11 of 14 are censored.
- **It is the most stable: split halves move by a median of 0.50 bars**, and by 2 or more on 4 of 14.
- On MXNZAR stoch_rsi it reads 7.91 where the point reading is 3.28. It refuses the transient dip because
  the later recovery pools it away.
- **Its break is the opposite one:** a real early crossing followed by a noisy recovery is read LATE. That
  is the costly direction, because the fade then routes to retire.
- Verdict: the stablest reading on our stores. Its known bias is in the costly direction on a
  dip-then-recover curve.

**O4 `upper_band` (capture plus 1 se).**
- 14 of 14 are censored.
- **BREAKS:** on our stores it never crosses, so it is curve-only under another name, and it biases every
  error late.
- Verdict: dropped.

**O5 `sustained` (the first k at which two consecutive points are both at or below cost).**
- 12 of 14 are censored.
- It equals the point crossing, rounded up, wherever the point crossing is not a one-bar dip.
- **BREAKS:** with K = 10 it cannot read a crossing at k = 10, and integer reading discards the
  interpolation, which costs up to one bar.
- Verdict: a weaker O2. Dropped.

**O6 curve only: the dial stays None and the curve is recorded.**
- No false "delay crossed" can happen.
- **BREAKS:** `attribute` skips the dial with *"dial never measured at creation"*, which is false: it was
  measured.
- Every delay-caused fade still routes to "genuine edge decay — retire" whenever no other dial crossed.
  That is the gap the row named, left open.
- Verdict: honest about uncertainty and silent where the consumer needs a number. **It does not close
  the gap.**

### 1.3 P2: the sweep length K, broken alone

| K | censored (point) of 14 |
|---|---|
| 5 | 13 |
| 10 | 11 |
| 20 | 6 |

- **K = 10 (the first attempt) BREAKS for daily strategies with long holds.** It censors 11 of 14. Five
  more strategies cross between 10 and 20, so at K = 10 they carry only "≥ 10". The live observed delay
  is 1.0 everywhere today, so it does not change any T1 attribution. It does lose information.
- **K = 5 breaks worse:** 13 of 14 censored.
- **K = 20** halves the censoring. Its cost is compute: 21 re-reads of capture per judgement, which is
  linear and cheap. Its break: with a short development window, the dates past warmup plus K shrink. The
  smallest window here (DPLM, 17 trips) still has thousands of bars, so this does not break on our stores.
- **The 1h choice (24) rests on one fact:** intraday vendor bars arrive 18-19 h late. It was not broken
  on stores because no T1 strategy is intraday (all 14 are 1d). That is NOT MEASURED HERE, and is
  stated.

### 1.4 P3: what an edge that outlasts the sweep records, broken alone

**C1: K as a censored lower bound (the first attempt).**
- `attribute` compares observed against K.
- An observed delay of K or more reads "delay crossed".
- That is wrong where the true crossing lies beyond the observed delay. It can only happen at an
  observed delay of K bars or more, which no telemetry row reaches (all read 1.0).
- The censored flag is carried, but **`attribute` does not read it**: it reads only the number. So a
  bound is consumed as a point.

**C2: None.**
- `attribute` skips the dial as "never measured".
- That is false on 11 of 14, which WERE measured and survive 10 bars.
- A fade at a 15-bar delay (a stalled feed) routes to retire.

**C3: K plus one, or infinity.**
- Infinity never crosses, which is the same as None, minus the false "never measured" label.
- `attribute`'s `_num` reads a float, so infinity passes it.
- It is untested downstream (`run_decay_monitor`, scorecard_writer column 17, `t2_live_run`).

**The measured HAC/iid ratio is median 0.91 (range 0.36 to 1.11).** On these daily rules, on-position
returns are NOT positively autocorrelated: holding a position does not make the summed returns' variance
exceed the iid figure. The first attempt's stated limitation (*"the iid standard error understates ...
under overlapping holds (Lo 2002)"*) **does not hold on our stores.** It is struck in step 2's reading,
not here.

### 1.5 Step-1 summary (no recommendation yet; that is step 3)

| Option | Breaks on our stores |
|---|---|
| O1 lower band | 3/14 read "delay crossed" by construction on T1; 3-bar split-half instability |
| O2 point | 1.56-bar instability; reads a transient dip |
| O3 isotonic | most stable (0.50); reads a dip-then-recover late |
| O4 upper band | never crosses |
| O5 sustained | a weaker O2 |
| O6 curve only | leaves the gap open |
| K = 10 | censors 11/14 |
| K = 20 | censors 6/14 |
| C1 censored K | `attribute` reads only the number |
| C2 None | mislabels measured as unmeasured |

**The first attempt's simulation worlds were not calibrated to these stores.** Its σ = 0.01 per bar at
c0 ≈ 97 bps per trip gave c0/se0 near 2. Here c0/se0 runs from 1.7 (AMD ma_cross) to 5.1 (MXNZAR stretch), median
about 2.5, and the cost is 12 to 88 bps. A fresh pre-registration must draw its worlds from these figures.
