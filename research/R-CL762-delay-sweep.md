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
