# R-CL762 — the delay sweep and the F28 delay dial (F196-SIGNAL-DELAY-UNMEASURED)

Session A5, worktree wt-A5, 2026-11-19. Row CL-762 (door row, K00:design), dispatched
from batch B-7 (Hussain, 2026-11-19: "yes").

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/creation_feedback.py`
`f28_block` writes `"delay_dial_bars": None` with the basis
`"delay": "never measured: no delay sweep exists (declared)"` on every judged row.

1. Cached data. `data/loop_state/bg_passes.jsonl` (live tree, 57 rows, 11 with an `f28`
   block): every block reads `delay_dial_bars: null`. That confirms the claim.
2. The docstring. f28_block's own docstring says *"None where a dial was never measured
   — the router skips it BY NAME"*. So this is a DECLARED gap, not a bug in the writer.
3. Provenance and scope. The declaration explains why the measurement is ABSENT. By
   clause (c) it says nothing about whether the strategies survive delay.
4. Consumers. `adaptive_apex/research/forward_feedback.py` `attribute` reads
   `profile.delay_dial_bars`. When it is None it records `("delay", "dial never measured
   at creation")` and goes on, so a fade caused by latency can only route to
   `ROUTE_DECAY` (*"genuine edge decay — retire ..."*). `testing/forward_intake.py`
   `profiles_from_passes` and `scripts/run_decay_monitor.py` carry the same None
   through.
5. The store of what happened. There is none: no delay sweep ever ran. See the
   measurement below for the first one.

The claim SURVIVES at step 5. It is answered by the code (step 2) plus the consumer
(step 4): the gap is real and declared.

## Check what exists

`tools/capability_inventory.py --check` found no module for "delay sweep", "signal delay",
"entry delay" or "lag sweep". For "execution delay" it found `research/fill_convention.py`,
`research/rejudge_bound.py`, `series/minute_bars.py`, `testing/forward_judge.py` and
`testing/promotion_judge.py`. A grep for `delay sweep|delay_sweep|signal_decay` across
`adaptive_apex/`, `scripts/` and `tools/` found only the f28_block declaration and
benchmark.py's FAULT_CLASS comment. What is reused:

- `fold_refit.capture_per_trip`. It is the ONE copy of the toll gate's statistic, and the
  cost dial's.
- `fill_convention.sensitivity`. It already compares the judged fill with the twin's next
  close, which is ONE delayed point at k = 1, read as a Sharpe shift. It is not a curve
  and not a dial. The sweep extends it on the cost-dial axis and does not duplicate it.

`fill_convention.py` is held whole by A4/F131. That is one reason the sweep lives in its
own module, `research/delay_sweep.py`. The other is that it is a different object.

## Differential

- **G1: the sweep was never built.** No code delays a decision by k bars and re-reads the
  capture.
- **G2: the sweep exists in another form and was never wired to F28.** The candidate is
  `fill_convention.sensitivity`, which reads judged-vs-twin. It is ruled out as the whole
  answer for three reasons. It reads a Sharpe shift at a single delay. It runs on the
  HOLDOUT. It yields no delay in bars, which is what `attribute` compares against
  `observed_delay_bars`.
- **G3: the dial has no meaningful definition**, so None is correct. Ruled out: the cost
  dial already defines a break-even, *"the cost at which net capture is zero"*. The same
  statistic read along the delay axis gives a well-defined break-even delay.

What separates them is the code (no k-bar re-timing exists anywhere) and the consumer's
units (bars).

## Gap

**Missing:** a measurement of the capture per round trip as each decision's execution is
delayed 0..K bars, and the dial it implies: the delay at which net capture reaches zero.
**Today, in its absence:** every judged row writes `delay_dial_bars: None`.
`forward_feedback.attribute` skips the delay dial on every strategy, so a fade caused by
latency, such as a stalled feed or the intraday vendor's 18-19 h late bars, cannot be
attributed to delay. If no other dial crosses, it routes to "genuine edge decay — retire".

**What the mechanism does that the check does not require.** The check only needs a
non-None number. The build also records the WHOLE curve with a standard error at each
point and the share of capture retained at each delay. It marks a censored lower bound
when the edge outlasts the sweep, and it picks the reading of a noisy curve by a
pre-registered simulation weighted toward the costly error.

## Classification

The dial is a RECORD. It feeds lesson ROUTING in the decay monitor, which "never edits a
recipe". It is not a gate, not money, not a venue order, not the universe and not
compliance. The row says so: *"the measurement asks no ruling, while making it a T2 gate
would be his"*.

Three new numbers enter the record path:
- K, the sweep length;
- the dial rule;
- the censoring convention.

Each is chosen a priori or by the simulation and is marked PROVISIONAL for Hussain
through amos-assistant. The build does not stop on them: they feed no trading decision.

## Pre-mortem

Assume that a month from now the fix has failed. The likely reasons:

- **(a) Noise.** The dial is read off a noisy, non-monotone curve and crosses early on
  sampling error. Live attribution then calls latency the cause and sends a false latency
  review. That is cheap.
- **(b) The opposite noise.** The curve crosses late, and a delay-caused fade still
  routes to retire. That is costly, and it is why the simulation weights late errors
  first.
- **(c) Overlap.** The iid standard error understates true error under overlapping holds
  (Lo 2002), so a band-based rule is falsely confident.
- **(d) The wrong object.** The judged station averages a grid, but the sweep walks the
  cited point. The record says so (`object_note`).
- **(e) Cost.** The judge's `cost` units differ from capture units. Both are log per
  round trip; pinned by test.
- **(f) A crash.** The sweep raises inside the judge. It is wrapped and never raises (the
  record pattern).

## Research (graded; the research leg's report, 2026-11-19)

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | Heston, Korajczyk & Sadka, "Intraday Patterns in the Cross-section of Stock Returns", arXiv 1005.3535 (read in full) | "The only reversal that is statistically significant is that for k=1"; reversal beyond lag 1 "disappear[s] using bid-to-bid and ask-to-ask returns" | NYSE, half-hour bars, 2001-2005 |
| A | Lehmann (1990), "Fads, Martingales, and Market Efficiency", QJE 105(1) (abstract) | weekly reversal profits "persist after corrections for ... bid-ask spreads and for plausible levels of transactions costs" | US equities, weekly |
| A | Moskowitz, Ooi & Pedersen (2012), "Time series momentum", JFE 104(2) (abstract) | "persistence in returns for one to 12 months that partially reverses over longer horizons" | 58 futures, monthly |
| A (contrary) | Huang, Li, Wang & Zhou (2020), "Time series momentum: Is it there?", JFE 135(3) (abstract) | "asset-by-asset time series regressions reveal little evidence of TSM" | same universe, monthly |
| A | Lo (2002), "The Statistics of Sharpe Ratios", FAJ 58(4) (abstract) | serial correlation can overstate an annual Sharpe "by as much as 65 percent" | fund returns |
| A | Ledoit & Wolf (2008), JEF 15(5) (abstract) | studentized time-series bootstrap for a Sharpe difference; Jobson-Korkie "not valid" with heavy tails | two-strategy test |
| A (contrary, by inference) | Bailey, Borwein, López de Prado & Zhu, "The Probability of Backtest Overfitting", JCF 2016 (abstract) | hold-out style checks are unreliable; a sweep re-reads the same history K+1 times | backtests generally |
| B | Concretum Group, "When execution delays erode short-term alpha" (sells premium research subscriptions and software) | SPY mean reversion: 31 bps per trade at the close, 27 bps at a 15-minute delay, 22 bps at the next open | one indicator, 611 trades, no standard errors |
| B | CXO Advisory's summary of Scholtus & van Dijk (2012) (CXO sells subscriptions) | "performance degrades for signal-execution lags greater than 200 ms" | US ETFs, 2009, millisecond scale |
| C | HackerNoon, "The five day delay test ..." | rerun at delays of 1, 2, 5 and 10 bars and read the shape | hypothetical; never leaned on |

What the sources imply:
- **Decided on A.** Delay curves are not monotone. HKS find a lag-1 effect, and MOP
  find persistence followed by reversal. So a first-point zero crossing can land on noise.
- **Also on A.** Adjacent delays are PAIRED, because they re-time the same trades.
  Serial dependence distorts the iid standard error (Lo).
- **Let B shape.** A measured per-trade decay exists at practitioner scale (Concretum).
- **The contrary reading (Huang et al.; Bailey et al.).** A per-strategy curve may sit
  inside its own noise band everywhere, and a scalar dial may be mostly noise.
- **Not in any source.** No fetched source defines "the delay at which net edge is gone",
  a minimum trade count, or interpolation between whole bars. Those are OURS, and the
  simulation has to justify them.

## Reconciliation

- **Code.** No re-timing exists. `capture_per_trip` is the one statistic and is read at
  k = 0 only.
- **Vault.** The row declares the gap and keeps any gate as Hussain's. R-CL-12 rules the
  five dials, and F28 ("addendum 301 cut 4") records them so that attribution can route.
- **Research.** Curves are non-monotone and noisy (A), and the dial has no A-grade
  definition.
- **Where they disagree.** The vault's dial assumes there is ONE crossing delay; the
  research says the curve can rise, as with bounce. Why: the F28 design predates any
  measurement, so this is an UNBUILT intent. It is reconciled by keeping the whole curve
  on the record and by choosing the dial rule on a non-monotone world (S4) as well as
  monotone ones.

## Own measurement (derived from data, measured on this tree's code over the live stores)

The source is `data/tester/t0_frozen.jsonl`: the 14 frozen T1 timing strategies (the
buy_and_hold legs excluded). Their series are the cached dailies under `data/cache/`,
read through `market_data._split_adjusted`. The rule walk is the judge's own
(`rs.SINGLE`, `_StepView`). For each strategy I took the gross capture per trip, in bps,
at execution delays of k = 0..10 bars over the whole history, on the same decision set
at every k.

- The captures FALL with delay:
  - CHFZAR stretch_reversion goes from 121 to 33 bps;
  - MCK stoch_rsi goes from 127 to 13 bps by k = 7;
  - MXNZAR stretch_reversion goes from 831 to 355 bps at k = 1 alone.
- No strategy's GROSS capture reaches zero within 10 bars. The crossing therefore hinges
  on the cost: CHFSGD's capture runs 51, 35, 30 ..., so at a fx-cross round trip of a few
  tens of bps it crosses within one to two bars.
- The curves are NOT monotone:
  - AMD breakout runs 392 → 213 at k = 5, then 354 at k = 10;
  - ATEYY macd rises 162 → 180 before it falls;
  - MXNZAR stretch_reversion dips to 101 at k = 3, then recovers to 237 at k = 5.

So the dial needs a rule that is robust to non-monotone noise, and the simulation includes
a non-monotone world (S4).

## Pre-registration (committed before the gate's first run)

The gate is `scripts/mc_cl762_delay_sweep.py`, which is committed with this note. Its
docstring carries the full design. In summary:

- **Rules compared (`delay_sweep.RULES`):**
  - `first_point_crossing`: the raw curve's first meeting with the cost, interpolated;
  - `isotonic_crossing`: the weighted (1/se²) non-increasing PAVA fit's first meeting;
  - `lower_band_crossing`: capture minus 1 se.
- **Worlds.** Five scenarios at N = 40 and 120 round trips, with σ = 0.01 per bar, cost
  0.004 and K = 10. Each truth is the noise-free run of the same code, calibrated before
  pre-registration and with no rule outcome read:
  - S1: k* 1.35;
  - S2: k* 5.46;
  - S3: censored;
  - S4: non-monotone, k* 4.31;
  - S5: k* 1.19.
- **Metrics.**
  - late = P(dial ≥ k* + 1). This is the costly error: retire instead of latency review.
  - early = P(dial ≤ k* − 1).
  - mae.
- **Decision.** Take the lowest WORST late rate among the rules whose early rate is
  ≤ 0.25 in every world. Ties within 0.02 go to the lowest pooled mae. If no rule meets
  the cap, that is recorded rather than re-tuned. The verdict is read on fixed seeds 762
  and 20261119 and confirmed on a fresh seed. A disagreement is recorded, never re-tuned.
- **Invariants.** I1 is the plant: legacy f28_block gives None where the truth crosses.
  I2 is the decision. I3 is determinism.
- **Materiality.** The 0.25 early cap and the 0.02 tie are CHOSEN A PRIORI. A false
  latency review costs a reading. A false retire costs a strategy. So the cap admits up
  to one false review in four, and the tie is one replication in 50, under the resolution
  of 150 replications. `DIAL_RULE` in the module is set to whatever the gate chooses. Its
  value at commit time (isotonic) was the a-priori favourite, written before any run, and
  I2 fails if the gate disagrees.

## Simulation results (run after 301ccc55; artifact `artifacts/mc_cl762_delay_sweep.json`)

| seed | first_point worst late / early | isotonic worst late / early | lower_band worst late / early | chosen | note |
|---|---|---|---|---|---|
| 762 (fixed) | 0.347 / 0.560 | 0.467 / 0.460 | 0.080 / 0.867 | lower_band | NO RULE MEETS THE EARLY CAP |
| 20261119 (fixed) | 0.380 / 0.547 | 0.493 / 0.420 | 0.100 / 0.900 | lower_band | NO RULE MEETS THE EARLY CAP |
| 4417 (fresh) | 0.347 / 0.553 | 0.453 / 0.453 | 0.093 / 0.880 | lower_band | NO RULE MEETS THE EARLY CAP |

- I1 GREEN on every seed: 0 of 1,500 dials are None where the truth crosses.
- The plant (`--plant-legacy`, seed 762) reads I1 RED, with 1,200 of 1,500 None.
- I3 GREEN: every repeat reproduces.
- **I2 RED as committed.** The gate's code requires the cap to be met. The
  pre-registered fallback chose `lower_band_crossing` on all three seeds, and
  `DIAL_RULE` is set to it. The a-priori `isotonic` is struck in the module,
  not deleted. Nothing in the gate was changed after the run (R3), so its
  verdict stays RED. That RED is the finding.

**THE FINDING.** At 40 to 120 round trips, which is the T1 population's range
(22 to 352 trips), no reading of a single strategy's delay curve places the
crossing within one bar of the truth both ways.

- Point and isotonic readings are late 27% to 49% of the time.
- The lower band is late at most 10% of the time, but early 78% to 90% of the
  time.

This is the contrary source's argument measured on our shipped path: Huang et
al., that a per-asset effect sits inside its own noise band. So the recorded
dial is an EARLY bound, and the basis says so in words. It errs toward a false
latency review, which is cheap, and away from a false retire, which is costly.

## Break-test before adopting (drill step 14)

1. **Reused holdout.** None. The sweep reads development dates only; the
   holdout is never touched.
2. **Hindsight labels.** None. The positions are the judge's causal walk
   (`_StepView`).
3. **Small N per cell.** This IS the finding, and it is not fixed by tuning.
   The dial is labelled an early bound, and the whole curve with its standard
   errors is kept so that a reader can see the band.
4. **Uncounted trials.** The K+1 re-reads select nothing and reach no verdict,
   so they are not trials. If the dial is ever made a T2 gate, which is
   Hussain's call, the re-reads would count (Bailey et al.). That is stated
   for the ruling.
5. **Cost differences.**
   - The judge's `cost` (log, per round trip) is compared with capture in the
     same units.
   - A delay re-times the turns and does not add any, so the cost is the same
     at every k.
   - The k = 0 point is the cost dial's own statistic on the sweep's dates.
     A test pins this.
6. **A settled ruling it re-opens.** None:
   - R-CL-12's five dials are filled, not changed;
   - R-CL476-1's judge fill is unchanged (the sweep reads closes and records
     only);
   - no gate is added.
7. **An existing module it duplicates.** None.
   - `fill_convention.sensitivity` reads ONE delayed point, as a holdout
     Sharpe shift.
   - `fold_refit.capture_per_trip` is REUSED, not copied.

**What breaks and is not fixed: the iid standard error.** Under overlapping
holds it understates the true error (Lo 2002), so the 1-se band is narrower
than one true standard error and the bound is less early than labelled. This
is recorded as a limitation and is a candidate for the Ledoit-Wolf bootstrap
if the dial is ever ruled into a gate.

**Scenarios the research covered.** The simulation covers:
- bid-ask bounce: S4 is non-monotone;
- persistence followed by partial reversal: S4;
- no decay: S3.

It does NOT cover heavy-tailed bar noise (Ledoit-Wolf's concern), because the
noise is Gaussian. That is recorded as a limitation and not simulated in this
build.

## Triangulation

- **Code (what runs).** Before this build no re-timing existed. Now
  `delay_sweep.record` runs inside `judge_survivor`, and its result is recorded
  in F28 and read by `forward_intake.profiles_from_passes`. A test pins that.
- **Vault (what was ruled).** R-CL-12's five dials, and the row's own
  instruction that a gate is Hussain's call.
- **Research (what is known).** A-grade sources show non-monotone, noisy
  curves, and the contrary source shows per-asset effects inside noise. The
  simulation reproduces the contrary on our path.
- **Where they disagree.** The vault's dial presumes one well-placed crossing,
  and the measurement says one strategy's crossing cannot be placed within a
  bar both ways at our trade counts. This is reconciled as an early bound plus
  the full curve, not a point dial.

**Agreement:** code, vault and research agree the gap was real and that the
dial is a record, not a gate. They DISAGREE on whether a single crossing delay
is estimable: the simulation (D) sides with the contrary A source. The dial
ships as a labelled one-standard-error early bound, and the rule choice is a
provisional for Hussain.
