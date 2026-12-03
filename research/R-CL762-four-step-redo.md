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

## Step 2 — the sources, read in full and graded

**What was read.** Read IN FULL from text extractions of the PDFs (pypdf, 2026-11-19), every page, by a research leg. Extraction defects are stated per paper below. Heston, Korajczyk & Sadka (arXiv 1005.3535) was read in full in the first attempt and is carried as it stands.

**Grading caveat.** "A" means peer-reviewed as attested in each file. Replication was not checked in this run.

| Grade | Source, depth, scope | Verbatim (page of the file / printed) | Bears on |
|---|---|---|---|
| A | Lo (2002), "The Statistics of Sharpe Ratios", FAJ 58(4). FULL text; the equations are garbled in extraction and the prose and Tables 1-4 are readable. Monthly mutual funds and hedge funds, 1963-2000. Lo was CSO of AlphaSimplex, which funded the work. | "can yield Sharpe ratios that are considerably smaller (in the case of positive serial correlation) or larger (in the case of negative serial correlation)" (p.2 / FAJ 37); "unless there is significant serial correlation in return series Rt, the robust Sharpe ratio estimator should not be used" (p.7 / FAJ 42) | which way the iid se errs |
| A | Huang, Li, Wang & Zhou (2020), "Time series momentum: Is it there?", JFE 135(3) (the published version). FULL text; the figures' axes are unreadable. 55 futures and forwards, monthly, 1985-2015. | "asset-by-asset time series regressions reveal little evidence of TSM ... While the t-statistic in a pooled regression appears large, it is not statistically reliable" (p.1 / 774); "there is no guarantee that pooling the data will help" (p.13 / 786) | per-asset noise; the contrary source |
| A | Ledoit & Wolf, "Robust performance hypothesis testing with the Sharpe ratio" (IEW WP 320, 2008; JEF 15(5), the publication not checked in the file). FULL text; the matrices are partly garbled. Simulation at T = 120; the only autocorrelated processes are AR(1) with phi = +0.2. Ledoit's affiliation is listed as Credit Suisse proprietary trading. | "such HAC inference is often liberal when samples sizes are small to moderate ... confidence intervals tend to undercover" (p.6 / 5); "We therefore recommend to always use the bootstrap method for time series data" (p.8 / 7) | paired differences; small-sample HAC |
| A | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting" (2015). FULL text; the figures are images and were not extracted. The authors promote their own PBO statistic. | "a 5% false positive probability only holds when we apply the test exactly once. However, we are applying the test on the same data multiple times" (pp.3-4); "Hiding trials will lead to an underestimation of the overfit" (p.24) | re-reading one history; a reading chosen after looking |
| NOT USED | Moskowitz, Ooi & Pedersen (2012); Lehmann (1990); Kaul & Nimalendran (1990); Ang & Bekaert (2007; cited inside HLWZ); Concretum (B); CXO / Scholtus & van Dijk (B); HackerNoon (C) | read at abstract depth or second-hand only, so nothing below rests on them | — |

### What the full texts change against step 1 and the first attempt

1. **The first attempt's limitation, "the iid se understates under overlapping holds (Lo 2002)", is withdrawn as stated.** It was written from Lo's abstract.
   - **For it:** Lo's full text gives the DIRECTION. iid understates under POSITIVE serial correlation and overstates under negative. Our step-1 ratio (median 0.91) is what weak or negative dependence produces, where iid is, if anything, conservative.
   - **Against it:** Ledoit & Wolf warn that HAC is liberal at small T. A Newey-West variance from few round trips is biased LOW, which would also pull the ratio under 1.
   - **Reconciled reading:** on our stores the iid se is NOT SHOWN to be understated, and NOT SHOWN to be adequate either. The question stays open: *"not established either way"*, measured, with the bias of the measuring tool named.
2. **The curve's points are PAIRED, not independent (Ledoit & Wolf: the variance of a difference carries the cross-covariance).** Delay k and delay 0 re-time the same trades over the same history.
   - Read this way, a per-point se says how uncertain the LEVEL is. It says much less about the DROP from k = 0 to k, which is what "delay" means.
   - **This is the deepest break of O1 (the lower band):** it subtracts a LEVEL uncertainty and reads the result as a DELAY. That is why ATEYY's band crossing (0.36) sits so far from its point crossing (8.4).
   - It also explains O3's stability in step 1. Pooling adjacent points uses the pairing, because neighbours move together.
3. **A first crossing over K + 1 points is a minimum over many looks.**
   - The research leg infers this; none of the four papers tests it.
   - It is consistent with Bailey et al. on re-reading one history. A raw first crossing (O2) is biased EARLY by noise as K grows. A pooled reading (O3) is less exposed.
4. **Per-asset evidence is noisy (Huang et al., the contrary source, read in full).**
   - A per-strategy scalar may sit inside its noise.
   - **For the consumer this argues for carrying the uncertainty beside the dial**, not for dropping the dial. `attribute` needs a number; the record can say how sure it is.
5. **Choosing the reading after the curves were seen is a selection (Bailey et al.).**
   - The first attempt compared three readings, then chose one. Those three are now counted trials.
   - Step 3's recommendation is made on grounds that are stated BEFORE the fresh pre-registration. Every reading compared in step 4 is named there in advance; none is added after.

## Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements considered

- **Is a dial at or under 1.0 bar ever RIGHT on T1?** Yes. If a strategy's edge is truly gone by the next close, the T1 twin's next-close fill really does kill it, and "delay crossed" is then the TRUE attribution. Step 1's F1 is therefore a break only for a reading that puts the dial at or under 1.0 WRONGLY. That is the false-twin-crossing rate, P(dial ≤ 1 | k* > 2), and step 4 measures it for each reading.
- **Use the pairing (step 2, point 2).** Neighbouring delays share their history, so the SHAPE of the curve is far better determined than its level. A reading that pools neighbours (the weighted non-increasing fit) uses this. A reading that subtracts a per-point LEVEL se (the lower band) mistakes level uncertainty for delay.
- **The many-looks bias (step 2, point 3).** A raw first crossing over 21 points is pulled early by noise. Pooling damps that.
- **Carry the uncertainty beside the dial, not instead of it (step 2, point 4).** The record already carries every point's se and the whole curve. No new field is proposed; the curve IS the uncertainty record.
- **Dropped:** the upper band and the sustained crossing (step 1 O4 and O5: they never cross on our stores), and a bootstrap se (Ledoit & Wolf's method). The dial does not use the se under the recommended reading, so a better se would not move it. That holds only if the recommendation below stands; it is recorded as a reopener if it does not.

### 3.2 The recommendation, each with its reason

**R-CL762-1: the dial is `isotonic_crossing`, the weighted non-increasing fit's first meeting with the round-trip cost.** It replaces `lower_band_crossing`, whose basis was the first attempt's fallback.

Reasons, all from steps 1-2:
- it is the stablest reading on our stores (split halves 0.50 bar apart, against 1.56 for the point reading and 3.0 for the band);
- it puts no dial at or under the twin's 1.0 bar on our stores, against 3 of 14 for the band;
- it uses the pairing, and is less exposed to many looks.

Its known cost: a dip-then-recover curve is read LATE. That is the costly direction, because the fade then routes to retire. Step 4 must measure that rate on store-calibrated worlds.

**R-CL762-2: K = 20 bars on daily and multi-hour bars, and 24 on 1h.**
- At K = 10, 11 of 14 strategies are censored; at K = 20, 6 are. Step 1 measured this, and the cost is about twice as many linear re-reads.
- The 24 on 1h stays a priori (a day of bars covers the vendor's 18-19 h lag). It is NOT measured, because no T1 strategy is intraday.

**R-CL762-3: an edge that outlasts the sweep records K as a censored lower bound, flagged, not None.**
- None tells `attribute` "never measured", which is false for a measured, surviving edge.
- At K = 20, only an observed delay of 20 or more bars reaches it, which is a stalled feed. Latency review is the right route for that.
- The break carried with it: `attribute` reads the number, not the flag.

**What is NOT recommended:**
- the curve only (step 1 O6: it leaves the gap open);
- the point reading (O2: the many-looks bias and the transient dip);
- the band (O1).

### 3.3 What step 4 must be able to overturn

Step 4 is a fresh pre-registration whose worlds are drawn from step 1's measured figures. It must be able to FALSIFY R-CL762-1, not merely rank the readings. It must also cover the scenarios the research named:
- a non-monotone dip-then-recover curve;
- no decay;
- per-asset noise at our trade counts.

## Step 4a — FRESH pre-registration (committed before the gate script exists)

**Gate:** `scripts/mc_cl762_redo.py`. It is written AFTER this commit and committed alone, before its first
run.

**Code under test, pinned by blob:** the gate refuses to run if either blob differs.
- `adaptive_apex/research/delay_sweep.py` blob `a6a76e09131ccfc8a006d5d69ff11728024c2893`.
- `adaptive_apex/research/fold_refit.py` blob `bc9ea683e790b29f47523e83c747efdbccd44c8a`.

Every estimate runs through `delay_sweep.curve` and `delay_sweep.dial` with the reading named explicitly.
`DIAL_RULE` is not read.

**Seeds:**
- fixed: `7621`, `20261120`;
- fresh: `4418`. Declared now and run once, after the fixed seeds.

**Readings compared, named in advance; none is added after:**
- `first_point_crossing`;
- `isotonic_crossing` (the step-3 recommendation);
- `lower_band_crossing` (the first attempt's).

**Worlds, drawn from step 1's measured store figures.** The same planted-impulse construction as the first
attempt: a decision at bar j holds H bars, and plants a drift that decays as phi^(t-j-1). The TRUTH is the
same code with the noise off. The worlds cross:

- **Trips N** in {20, 60, 130, 260}. These are the stores' quartile-spanning trade counts (17 to 264).
- **Signal to noise c0/se0** in {1.7, 2.5, 5.0}. These are the stores' minimum, median and maximum. The
  noise sd is SET per world so that the expected c0/se0 hits the target.
- **Truth shapes:**
  - FAST, k* about 1.5;
  - MID, k* about 5;
  - SLOW, k* about 12;
  - NONE: no crossing within 20;
  - BOUNCE: a one-bar reversal, then decay, k* about 5.

  The shapes are tuned on the noise-free truth only, never on a noisy draw.
- **Cost** 0.0025 (25 bps, near the stores' median of 21-25).
- **Holding period** H = 11, the stores' median.
- **K** = 20 for the readings. K = 10 is also read, for R-CL762-2.
- **Replications:** 60 per world per seed. That is 60 worlds × 60 = 3,600 sweeps per seed.

**Metrics, per reading per world:**
- **late** = P(dial ≥ k* + 1). The costly error: the fade routes to retire.
- **early** = P(dial ≤ k* - 1).
- **false twin crossing** = P(dial ≤ 1.0 | k* > 2). This fires on EVERY T1 telemetry row, which all read
  1.0.
- **censor recall** = P(censored | truth NONE).

**FALSIFICATION of R-CL762-1 (isotonic).** The recommendation is OVERTURNED on the fixed seeds if ANY of
the following holds:
- **F-a:** in some world, isotonic's late rate exceeds the point reading's by more than **0.10**.
- **F-b:** in some world with k* > 2, isotonic's false-twin-crossing rate exceeds **0.05**.
- **F-c:** isotonic's worst late rate over the worlds with N ≥ 60 exceeds **0.35**. A dial wrong that often
  in the costly direction is not one to hand `attribute`. If F-c fires, the ask becomes CURVE ONLY at the
  failing N.

Why these values (chosen a priori):
- 0.10 is one extra false retire in ten.
- 0.05 is lower because a false twin crossing repeats on every T1 row, every day.
- 0.35 is a little worse than one in three. Below N = 60 the per-asset noise of step 2 is expected to defeat
  any reading, and that is reported, not gated.

**R-CL762-2 (K = 20) is overturned if** isotonic's worst late or worst early rate at K = 20 exceeds its rate
at K = 10, on the worlds whose k* lies under 10, by more than **0.05**. That would be the many-looks cost of a
longer sweep outweighing the reduced censoring.

**R-CL762-3 (censored K) is overturned if** isotonic's censor recall at N ≥ 60 is below **0.80**. In that
case a "survives 20 bars" record would be wrong too often to stand as a bound.

**Confirmation.** The fresh seed must agree on every overturn or stand verdict. A disagreement is recorded as
UNSTABLE for that criterion and goes to Hussain as such. Nothing is re-tuned.

**Invariants:**
- I1: the planted legacy F28 block (no sweep) reads None where the truth crosses (RED), and the shipped one
  reads a number (GREEN).
- I2: the blob pins match.
- I3: a repeated seed reproduces every figure.

## Step 4c — results (run after 9a147b8f; artifact `artifacts/mc_cl762_redo.json`)

**Invariants**
- I2 blob pins: GREEN.
- I1: GREEN on every seed, with 0 of 2,400 dials None where the truth crosses. The plant (`--plant-legacy`, seed 7621) reads I1 RED, with 1,920 of 2,400 None.
- I3: GREEN.
- The fixed seeds 7621 and 20261120 and the fresh seed 4418 AGREE on every criterion below, so nothing is UNSTABLE.

**Every pre-registered criterion FIRES, on all three seeds**

| Criterion | Fixed 7621 | Fixed 20261120 | Fresh 4418 | Overturns |
|---|---|---|---|---|
| F-a: isotonic late exceeds point late by more than 0.10 | fires | fires | fires | R-CL762-1 |
| F-b: isotonic false twin crossing above 0.05 where k* > 2 | fires | fires | fires | R-CL762-1 |
| F-c: isotonic worst late at N ≥ 60 above 0.35 | fires (0.60) | fires (0.60) | fires (0.60) | R-CL762-1, so the ask becomes CURVE ONLY |
| P2: K = 20 worse than K = 10 by more than 0.05 | fires | fires | fires | R-CL762-2 |
| P3: censor recall at N ≥ 60 below 0.80 | fires (0.65) | fires (0.575) | fires (0.60) | R-CL762-3 |

**Each reading at N ≥ 60, by signal-to-noise (seed 7621)**

| Reading | SNR | Late (max / mean) | Early (max / mean) | False twin crossing (max) | Censor recall (min) |
|---|---|---|---|---|---|
| first_point_crossing @20 | 1.7 / 2.5 / 5.0 | 0.38 / 0.28; 0.40 / 0.31; 0.40 / 0.23 | 0.75 / 0.51; 0.60 / 0.41; 0.62 / 0.28 | 0.50; 0.45; 0.33 | 0.35; 0.35; 0.90 |
| isotonic_crossing @20 | 1.7 / 2.5 / 5.0 | 0.57 / 0.45; 0.60 / 0.44; 0.50 / 0.28 | 0.53 / 0.36; 0.50 / 0.28; 0.40 / 0.19 | 0.20; 0.12; 0.00 | 0.65; 0.72; 0.95 |
| lower_band_crossing @20 | 1.7 / 2.5 / 5.0 | 0.15 / 0.05; 0.10 / 0.05; 0.12 / 0.05 | 1.00 / 0.86; 1.00 / 0.80; 0.93 / 0.65 | **0.95; 0.90; 0.80** | 0.00; 0.05; 0.47 |
| isotonic_crossing @10 | 1.7 / 2.5 / 5.0 | 0.40 / 0.29; 0.55 / 0.30; 0.40 / 0.16 | 0.57 / 0.40; 0.47 / 0.27; 0.40 / 0.17 | 0.23; 0.12; 0.00 | 0.70; 0.80; 0.95 |

### What the step-4 results decide, by the pre-registration's own words

**R-CL762-1 is OVERTURNED.** The isotonic reading is late (the costly direction) on up to 60% of draws, even at 260 round trips. The pre-registered consequence of F-c is: *"the ask becomes CURVE ONLY at the failing N"*. F-c fails at every N ≥ 60 and every signal-to-noise level tested.

**The NEW ask:** the dial records None. The basis says it was MEASURED, that no reading of one strategy's curve places the crossing reliably at the estate's trade counts, and that the curve with its standard errors is on the record. The curve stays.

No reading is reliable, and the in-force one is the worst on the consumer's terms. The lower band, the provisional in force since 5e4da2a3, puts up to 95% of dials at or under 1.0 bar where the true crossing is beyond 2. With T1's built-in 1.0-bar fill, that would read "delay crossed" on every telemetry row of a new pass.

**R-CL762-2 is OVERTURNED.** K = 20 reads worse than K = 10 (the many-looks cost). K stays 10 (24 on 1h, unmeasured). Under curve-only, K sets only how long a curve is recorded.

**R-CL762-3 is OVERTURNED.** At N ≥ 60 the reading reports "survives the sweep" on only 0.575 to 0.65 of the true no-crossing worlds, so a censored bound is not trustworthy either. Under curve-only the question is moot: no dial is recorded either way.

**What this does to the gap (R3).** The row's mechanism, *"a reading of how much of its edge survives the delay"*, IS built: the curve, measured on every judgement. The dial `attribute` compares against cannot be honestly filled from ONE strategy's curve at our trade counts.

This is the build-not-moving-the-verdict finding R3 names: the gap is larger than the build. A trustworthy delay dial needs either many more trades per strategy, or pooling across a family. Pooling would be a new mechanism with its own four steps, and it is not built here. The decay monitor keeps skipping the delay dial, now with a TRUE reason: measured, and not reliable.

**Agreement:**
- The stores (step 1), the full-text sources (step 2) and the fresh simulation (step 4) AGREE: one strategy's delay curve is too noisy at 17 to 264 round trips to place a crossing within a bar. Huang et al. (A, the contrary source) said this of per-asset evidence, and the simulation reproduces it on the shipped path.
- They DISAGREED with step 3's recommendation. Step 3 read the stores' split-half stability as reliability. The simulation shows stability is not accuracy: the isotonic fit is stable and late.
- That disagreement is resolved by the pre-registered rule, not by re-tuning: CURVE ONLY.

*Dated note, 2026-12-03 (session A5, worktree wt-A5; F196 / CL-762; appended, nothing above changed):* the results above (commit c827779e) were scored against the Step 4a pre-registration, committed as **85981ce2** before the gate `scripts/mc_cl762_redo.py` existed. The gate was committed alone as 9a147b8f, and the results followed it. The results named the gate commit but not the pre-registration's commit, so `tools/ask_readiness.py` read C1 NOT READY (F272 / CL-1043; close F196-20261119T145146Z-282, run 1). This note supplies that citation. The order it states is the one git records: `git log -- research/R-CL762-four-step-redo.md` lists 85981ce2 (2026-11-19 14:06:49Z) before c827779e (14:19:22Z). No figure, criterion or verdict above is changed.
