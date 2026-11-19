---
tags: [build, milestone, M00]
milestone: 00
status: complete
---

# Milestone 00 — working notes

Spec: [[milestone-plan]] · Blockers: [[open-items]]

## Decisions taken during the build

- Ran the actual `stage0/universe_measurement.py` from
  `C:\dev\AdaptiveApex\meridian-reference`, imported via `importlib` and
  called unmodified (`report()`, `stressed_correlation()`,
  `regime_windows()`, `vol_ratio()`, `years_to_evidence()`) — not
  reimplemented from this doc. A prior M0 result, if one existed from
  reading the docs alone, is superseded by this one; this is the artifact
  of record.
- **Ring-fence run (BTC-USD alone):** used `data/BTCUSDT_1d_full.csv`
  (Apex's actual BTCUSDT daily series, spot-checked against
  `BTC_DATA/BTCUSDT-1d-2020-06.zip` — open/high/low/close match exactly for
  2020-06-01..03). This is the real price history, not the synthetic
  fixture. n=1, so ρ̄ is undefined (nothing to pair against) and effective
  breadth is *structurally* forced to 1.00 by the formula
  `n/(1+(n-1)ρ̄)` — not a measured value that happens to be low.
- **Full prequalified universe (placeholder) run:** used the 8-instrument
  set in `adaptive_apex/data/markets/*.jsonl` (BTC-USD, ETH-USD, AAPL, MSFT,
  EURUSD, GBPUSD, XAUUSD, WTI), per `MANIFEST.json`. Per the plan's own
  framing this is explicitly a placeholder — Apex has not defined a
  prequalified universe at its current single-instrument scope, and this
  data is synthetic (`"generated": 8` in the manifest), 5-minute bars over
  90 days, not real market history for the non-BTC instruments.
- **By asset class:** not applicable at current scope — recorded as such,
  not silently skipped (see Measurement output below).

## Measurement output

### Ring-fence: BTC-USD alone (real daily history)

Source: `data/BTCUSDT_1d_full.csv`, confirmed derived from `BTC_DATA/*.zip`.

- Range: 2017-08-17 → 2026-05-31 — 3,209 calendar days, **≈8.8 years**
  (3,180 daily bars, 3,179 log returns). Corrected from an earlier ≈12.6y:
  that figure divided by 252 (a trading-year convention), but crypto trades
  365 days/year, not 252 — the same hardcoded-252 issue flagged in caveat 2
  below, caught here too. 3,209 days ÷ 365 ≈ 8.8y; the bar count (3,180) is
  consistent with that span once the 31-day gap below is netted out
  (3,209 − 31 = 3,178 ≈ 3,179 return-observations).
- **Data quality note:** one 31-day gap in the series, ending 2025-12-01 —
  `BTC_DATA/BTCUSDT-1d-2025-11.zip.CHECKSUM` exists but the matching
  `.zip` is missing from the directory, so November 2025 is absent from the
  consolidated CSV. Not corrected here (read-only measurement); flagged for
  whoever maintains `BTC_DATA/` to backfill.
- Non-overlapping 63-day windows: 50 (clears §46.9's 20-window minimum by a
  wide margin on raw count; the gap above doesn't change this materially)
- Volatility ratio: 1.000 (floor 1/√1 = 1.000 — trivial at n=1)
- **Mean pairwise correlation (ρ̄): undefined** — no second stream to pair
  BTC against.
- **Effective breadth: 1.00** — not a measurement, a structural consequence
  of n=1. Per the tool's own verdict thresholds (`report()`'s reading
  logic, eff < 2): *"The universe is close to a single position... Stage 3
  cannot be reached on evidence within any practical horizon"* without
  either genuinely uncorrelated additional return streams or accepting
  that ceiling.
- Worst 63-day drawdown window (context only, ρ̄ still not computable at
  n=1): 2018-10-13 → 2018-12-15.

**Years to significance, single-instrument BTC-USD (eff_breadth=1, so
portfolio Sharpe = single-stream Sharpe):**

| Sharpe | portfolio Sharpe | years to clear zero (lower 95% bound) |
|---|---|---|
| 0.20 | 0.20 | 67.7 |
| 0.30 | 0.30 | 30.1 |
| 0.50 | 0.50 | 10.8 |
| 0.80 | 0.80 | 4.2 |

This table does not depend on bar frequency or window size — it's purely
`(t_crit / portfolio_sharpe)^2` — so it's valid regardless of the data
gap above, and it's unaffected by the years-of-history correction above
(that correction is about the calendar span of the *input*, not this
formula).

**Existing history is sufficient only at single-stream Sharpe ≥ 0.55** —
below that, the years-to-clear-zero exceeds the ≈8.8 years of BTC-USD
history Apex actually has, so the evidence window hasn't been reached yet
even in principle at lower assumed Sharpe. Solving
`8.8 = (1.645 / Sharpe)^2` gives the breakeven at Sharpe ≈ 0.557.

*Dated note, 2026-11-19 (F13 / CL-799, register row Z3 M14-BREADTH-RESTATED, session A10; ledger addendum 1327; research/R-CL799-breadth-restated.md in the repo):* **the table above is SUPERSEDED AS THE BOOK'S FIGURE.** It stays true of one stream, and is marked here rather than struck, because a strike would read as a retraction of a correct measurement (reading R-CL799-2, in force as built). Measured 2026-11-19 on the live stores:

- The traded pair BTC-USD + XRP-USD gives effective breadth **1.37** (section 18's count). The years barely move: 49.6 / 22.0 / 7.9 / 3.1. This is the result Z3 predicted for this quantity.
- The HELD BOOK (5 admitted strategies) gives a ruled representative rank of **3.97**, with a realised scaling of 3.57-3.77 and a co-active floor of 3.22. Its years-to-evidence at Sharpe 0.2 / 0.3 / 0.5 / 0.8 are **17.0 / 7.6 / 2.7 / 1.1** one-sided (this table's convention), and **24.2 / 10.8 / 3.9 / 1.5** two-sided (FIX4, the ruled convention).

The book's replayed history is the window its members were admitted on, so it supplies no fresh evidence. The fresh horizon is the paper window. Read the ledger addendum for the figures' sources and limits.

### Full prequalified universe (placeholder): 8-instrument synthetic set

Source: `adaptive_apex/data/markets/*.jsonl`, 25,920 aligned 5-minute bars,
2025-01-01 → 2025-03-31 (90 days), no NaNs after alignment.

- Mean pairwise correlation (ρ̄): 0.002
- **Effective breadth: 7.89** (from 8 nominal)
- Breadth ceiling at this ρ̄: 496.23 (i.e. this ρ̄ is not the binding
  constraint at any realistic n)
- Volatility ratio: 0.356 (floor 1/√8 = 0.354 — close to floor, as expected
  for near-zero correlation)
- Effective bets (eigenvalue spread): 8.00
- Stress vs. full sample: full-sample ρ̄ 0.002 → breadth 7.89; worst
  63-window ρ̄ **−0.026** → breadth 8.00 (breadth *gained*, not lost, in
  the worst window)

**Years to significance, 8-instrument placeholder (eff_breadth=7.89):**

| Sharpe | portfolio Sharpe | years to clear zero |
|---|---|---|
| 0.20 | 0.56 | 8.6 |
| 0.30 | 0.84 | 3.8 |
| 0.50 | 1.40 | 1.4 |
| 0.80 | 2.25 | 0.5 |

Tool's own verdict (eff > 4): *"Breadth is not the binding constraint.
Sharpe and the cost floor are."*

**Caveats on this run, both load-bearing for how to read it:**
1. This dataset is synthetic (per-instrument independent generation, not
   real market history) and near-zero, sign-flipping correlation under
   stress is exactly what an independently-generated series produces — it
   is *not* evidence that real cross-asset correlation stays low or falls
   in stress. The opposite is the empirically expected behaviour in real
   markets (the tool's own docstring says so). Treat this run as a
   plumbing check on the measurement code, not as evidence about Apex's
   real universe.
2. `report()`'s "approx years of history" (102.9) and "non-overlapping
   windows" (411) lines hard-code a 252-day trading year and 63-*day*
   windows; this data is 5-*minute* bars over 90 real days, so those two
   printed lines are in the wrong units and are not meaningful as printed.
   Every other figure (ρ̄, effective breadth, vol ratio, effective bets,
   years-to-evidence) is unit-independent and stands as reported.

### By asset class

Not applicable at current scope. Apex holds exactly one live/paper
instrument (BTC-USD); the 8-instrument placeholder set has exactly one
member per asset class (CRYPTO/EQUITY/FX/COMMODITY), so within-class ρ̄ is
undefined for the same structural reason the ring-fence ρ̄ is (n=1 per
class). Recorded as not-applicable-at-current-scope per the plan's own
instruction, not silently skipped.

## Surprises / where the plan didn't match the code

- The plan's Build step 1 describes three runs (full universe, ring-fence,
  by asset class) as if the same underlying data feeds all three. In
  practice the only *real* price history Apex has is single-instrument
  BTC-USD (`data/BTCUSDT_1d_full.csv` / `BTC_DATA/*.zip`); the multi-
  instrument data that exists (`adaptive_apex/data/markets/*.jsonl`) is a
  synthetic fixture at a different bar frequency and a 90-day window, not
  a second real dataset. The "full universe" and "by asset class" runs are
  therefore placeholders in a stronger sense than the plan implies: not
  just "not yet scoped," but "no real multi-instrument data exists to run
  them against yet at all."
- Found a real data-integrity issue in `BTC_DATA/` while sourcing the
  ring-fence input: November 2025's `.zip` is missing (only its
  `.CHECKSUM` file is present), producing a 31-day gap in the daily
  series. Diagnostic only — did not touch `BTC_DATA/` or the consolidated
  CSV, per this milestone's read-only scope.

## Questions for the operator

- None. This milestone is diagnostic, not a governance or operator
  decision point.

## Bottom line

At Apex's current single-instrument scope, effective breadth is
structurally 1.00 — not measured-low, forced-to-1 by having one stream.
Reaching a Stage-3-worthy lower-confidence-bound-above-zero on BTC-USD
alone requires 4–68 years depending which single-stream Sharpe (0.2–0.8)
turns out to be true, against ≈8.8 years of history actually available —
sufficient today only if single-stream Sharpe turns out to be ≥0.55; below
that, the evidence window hasn't even theoretically been reached yet, no
matter how much longer the strategy runs correctly. No plausible near-term
path exists to shortening that window except adding genuinely uncorrelated
return streams (which the
8-instrument placeholder run shows *can* work — ρ̄≈0 there drove effective
breadth to 7.89/8 and cut the years-to-evidence table by roughly the
√breadth factor the theory predicts) — but no such real second stream
exists in Apex today. This is the concrete, measured version of Milestone
13's stated risk: the evidence window BTC-USD alone can ever produce may
be longer than any practical build/validate iteration loop, and that's a
fact about the universe, not about the strategy that hasn't been chosen yet.
