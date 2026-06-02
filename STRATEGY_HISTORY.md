# Adaptive Apex — Strategy History

A running record of strategies tested, what was learned, and what informs the
next strategy. Each entry is written **after** measurement, not before.

The purpose of this document is to make cross-strategy learning possible.
Without it, every new strategy gets designed from scratch and we forget why
the previous ones failed.

**Writing rules:**

- Each entry must include: (1) the hypothesis tested, (2) the measured outcome,
  (3) the verdict, (4) what was learned that informs future work.
- Every claim must be falsifiable or attributable. No vague language
  ("didn't work very well"); state the numbers ("+9.44 bps gross, t=0.69,
  killed per criteria 2/3/4").
- No "if we had tuned X it would have worked." That is in-sample optimization,
  not learning. Record what was tested and what happened.
- Parameters are committed **before** measurement and judged against
  pre-committed kill criteria. They are not chosen by the measurement.

---

## Project scope

All strategies tested have used **BTC-USD spot only**. This is a deliberate
scoping decision: keeping the asset universe to one during infrastructure
development means we measure strategy effects rather than cross-asset
interaction effects. The measurement framework is designed to generalize to
other assets later, but none have been tested.

Sharia-compliance constraints (spot-only, no leverage, no shorting, no
interest-bearing instruments) further narrow the eventual asset universe.
Scope will broaden later.

**Data:** BTC/USDT from Binance, 2023-01-01 to 2026-05-22 (1238 daily bars,
7427 4H bars). BTC/USDT is used as a proxy for BTC/USD; acceptable for
research, but venue-native data would be preferred for production cost
modeling.

---

## Transaction cost (the number every verdict depends on)

**Round-trip cost: ~80 bps (measured).** Not the 32 bps originally assumed.

Measured 2026-05-31 against real Kraken spot fills: two 0.0001 BTC market
orders at the lowest volume tier. Taker fee = 40 bps per side = **80 bps
round-trip in fees alone**. Spread crossed twice on market orders adds more
on top (not cleanly isolated; all-in estimate ~85-95 bps).

This correction reframes every strategy verdict below. The original 32 bps
was an unvalidated assumption that made unprofitable strategies appear closer
to viable than they were. The honest bar for a viable strategy is now roughly
**130-160 bps gross** (to clear ~80-90 bps cost with a safety margin) — a
brutal target for retail price-action signals.

**Cost lever identified:** maker (limit) orders cost ~62 bps round-trip in the
corrected cost model vs ~92 bps for taker (market) orders. Switching execution
style could nearly halve cost. This has not yet been validated with a real
limit-order fill — do not assume the lower number until measured.

---

## v1 — trend_breakout_v1

**Purpose:** Test the end-to-end gate pipeline on real data with a simple
trend-following strategy. Edge measurement was secondary to infrastructure
validation — this was a vehicle to exercise the whole system (compliance,
features, alpha, cost, economics, kernel, lifecycle) on real data, not a
serious bid for edge.

**Hypothesis:** BTC trends continue once they start, especially when confirmed
by a 4H breakout above the 20-bar high, with at least one of (range expansion,
volume confirmation), during a strong daily uptrend.

**Specification:**
- Long-only
- Daily regime: `trend_up` (close > ema_200 AND ema_50 > ema_200) AND adx_14 ≥ 22
- 4H trigger: `breakout_up` AND (range_expansion OR volume_confirmed)
- Stop 113 bps, Target 150 bps (R/R = 1.33)
- Horizon 15 days (90 4H bars)

**Measurement (honest, post-Phase-5, at corrected 80 bps cost):**
- 47 entries fired out of 7223 candidate bars (0.65% fire rate)
- 28 take-profit / 19 stop-loss
- Overall realized: **+62.56 bps gross / −17.44 bps net**
- Overall SEM 39.59 bps; **t-statistic +1.58**
- Hit-target rate 60% (above the R/R breakeven of ~43%)

**Verdict: KILLED.**
- t = 1.58 < 2.5 → not statistically significant
- Net −17.44 bps at real cost → unprofitable
- Direction was positive (gross > 0) but neither statistically nor
  economically sufficient.

**What we learned:**
1. The infrastructure works end-to-end.
2. The earlier v1 measurement (255 entries, +37 gross / +5 net) was **wrong** —
   the calibration filter (trend_up + breakout_up only) didn't match v1's
   actual entry logic (which also requires ADX ≥ 22 and a confirmation). Fixed
   in Phase 5 by having calibration call `forecast()` directly. Lesson:
   measurement code that duplicates strategy logic will eventually disagree
   with it.
3. At the corrected 80 bps cost, v1 was always a loser. The wrong 32 bps
   assumption made it look marginal (+30 net) when it was actually −17 net.
4. v1's R/R (1.33) was too tight to carry enough cushion against real cost.

**Status:** Retired. Not deployed. Baseline future strategies must beat.

---

## v2 — mean_reversion_v2

**Purpose:** First attempt at a strategy that might actually have edge. Tested
a fundamentally different hypothesis from v1 (reversion, not momentum) to
expand the evidence base.

**Hypothesis:** BTC mean-reverts after sharp drops within larger uptrends.
When the daily trend is up but the 4H close has dropped ≥2 standard deviations
below its recent 12-bar mean, the drop is more likely to reverse than continue.

**Hypothesis origin:** Proposed by Claude after v1's null result. The operator
did not have a strong independent view and accepted it as "reasonable enough
to test." Recorded honestly because it matters: the hypothesis was not
independently owned, and it turned out to be wrong. Claude does not have
reliable market-behavior insight — pattern-matching against plausible-sounding
strategies is not the same as predicting what works. Future strategies need a
genuine hypothesis commitment from the operator, not deference to whatever
Claude proposes.

**Specification:**
- Long-only
- Daily regime: `trend_up` = True
- 4H trigger: `zscore` of close ≤ −2.0 (12-bar lookback, excluding current bar)
- Stop 113 bps, Target 250 bps (R/R = 2.21)
- Horizon 15 days (90 4H bars)

**Measurement (BTC 2023-2026):**
- 411 entries fired out of 7223 candidate bars (5.69% fire rate)
- 254 stop-loss / 156 take-profit / 1 time-exit
- Overall realized: **+9.44 bps gross** (= −70.56 bps net at 80 bps cost)
- Overall SEM 13.58 bps; **t-statistic +0.69**
- Hit-target rate 38%; hit-stop rate 62% (stops out 1.6× more than it hits target)
- Largest bucket (n=129): −10.36 bps gross, t = −0.45 (negative, statistically zero)

**Verdict: KILLED** (three of four pre-committed kill criteria triggered):
1. Fewer than 100 entries → PASSED (411)
2. Realized gross < 60 bps in largest bucket → FAILED (−10.36)
3. Hit-target rate < 45% in largest bucket → FAILED (35.66%)
4. Realization ratio < 0.20 → FAILED (~0.10)

Four-way matrix: t = 0.69 < 2.5 AND gross << 80 bps → **kill fast.**

**What we learned:**
1. The "drops within uptrends mean-revert quickly" hypothesis is **wrong** on
   BTC 2023-2026 at the 4H timescale. Drops continue more often than they
   reverse (62% hit-stop vs 38% hit-target).
2. This is structural, not parameter sensitivity. The two largest buckets
   (n=129, n=99) had clearly negative gross edge. No threshold change that
   keeps the strategy recognizable would rescue it.
3. The few high-edge buckets (n=1 each, +200 to +345 bps) are single
   observations with effectively infinite uncertainty. Meaningless. Resist
   reading narrative into them.
4. Predicted edge was overstated ~10× (forecast ~80-150 bps; realized +9). The
   forecast magnitude was anchored to v1's ceiling for symmetry, not derived
   from data.

**Status:** Retired. Hypothesis falsified on this dataset. Not deployed.

---

## Cross-cutting learnings (after v1 + v2)

Two strategies measured, both killed. Each null result narrowed the problem
space. What follows is what we now know, separated from what we still don't.

### What we know

1. **The cost barrier is brutal and was underestimated.** Real round-trip cost
   is ~80 bps (measured), not 32 (assumed). The viable-strategy bar is
   ~130-160 bps gross with safety margin. Both strategies tested were far below
   this once measured honestly.

2. **Predicted edge has been systematically overstated.** v1's forecasts were
   ~0.5× realized; v2's were ~0.1×. Both forecast formulas extrapolated a
   "reasonable-looking ceiling" rather than calibrating to historical outcomes.
   Future forecasts should be data-calibrated or stated as direction-only.

3. **The drift problem is real and was active.** The pre-Phase-5 calibration
   filter didn't match v1's actual entry logic, inflating its measured edge.
   Now prevented: calibration calls `forecast()` directly (single source of
   truth).

4. **Hit-target rate above breakeven is necessary but not sufficient.** Both
   strategies beat their R/R breakeven hit rates and still failed, because cost
   wiped out the cushion.

5. **Sample-size-1 buckets are seductive and meaningless.** Resist interpreting
   them.

### What we don't know

1. Whether BTC has *any* exploitable edge at the 4H timescale for retail-cost
   participants. Two failures isn't proof of none — but it's evidence worth
   taking seriously.
2. Whether the failures were timescale-specific or strategy-specific. Both v1
   and v2 ran at 4H. Untested: daily or weekly.
3. Whether 2023-2026 is representative of BTC's future (no multi-year bear or
   sideways regime in the sample).
4. Whether the hypotheses tried are crowded. We have priors, not direct evidence.
5. Whether the failures are BTC-specific. Only BTC has been tested.

### Execution validation (separate from strategy edge)

The full live execution path was validated end-to-end against Kraken
(2026-05-31): real buy and sell orders filled and reconciled against the
broker's view, at trivial size (0.0001 BTC). The muscle works. This is also
where the 80 bps cost reality was measured. Cost: $0.057 — cheap tuition for
correcting an assumption that underpinned every strategy decision.

---

## What this points toward for v3 (not yet chosen)

v3 should be designed from principle, **not** as a reflexive correction of
v2's specific failure. The cost reality forces the design: v3 needs either
enough edge to clear ~130-160 bps gross, OR a structure that reduces cost.

Three dimensions to change (pick deliberately, document the choice):

- **Timescale.** 4H may be too noisy for retail cost. Daily/weekly has more
  signal per trade and fewer trades, so cost matters less in aggregate.
- **Signal source.** v1 and v2 were both price-action only. A different,
  potentially less-crowded source (on-chain, funding, vol structure) is an
  option — at the cost of data-engineering complexity.
- **Structure.** Trade-by-trade timing vs regime allocation ("be in BTC during
  clean uptrends, in cash otherwise"). Lower frequency, higher conviction per
  decision.

The unpopular option that stays on the table: two null results is enough to
ask whether retail BTC at this timescale has available edge at all, before
committing more time. Revisiting the framing is not giving up; it is checking
the work points at the right problem.

---

*Last updated: 2026-05-31. Strategies measured: 2 (v1, v2). Working strategies
found: 0.*