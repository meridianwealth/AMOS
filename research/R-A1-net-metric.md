# R-A1 — the strategy net% metric is implausible (30M% etc.)

Filed 2026-09-16 under the full-liveness mandate's methodology (graded research →
break-test → MC → scenario cross-check → implement, modular).

## The gap / bug, named (R3)
The live databank shows net returns of 48,502% (S-BG-0239) and 30,128,317%
(S-BG-7903). **Root cause, verified empirically:**
1. `scripts/measure_strategy_metrics.py::_series()` reads the RAW `value` column of
   `data/cache/<sym>_daily.csv`. The split-adjusted `adjusted_close` sits UNUSED in the
   sibling `_ohlcv.csv`. So a stock split or a vendor glitch appears as a real return.
2. The compounding loop has NO plausibility guard. MXNZAR has one bar 0.0009→0.9459 =
   **+105,000% in a day** (impossible for a forex cross — a data error); AMD has three
   >30% bars (split-shaped). One such bar compounds the whole `net` into nonsense.
[S1: both verified by reading the series this session — worst-bar scan printed.]

## Alternatives (four), tiered
- **A. Winsorize/cap per-bar returns** (clamp |r| ≤ X%). Break-test: a real crypto day of
  +45% is legitimate and would be silently clipped; X is arbitrary [S1: crypto daily moves
  routinely exceed 30%]. Rejected as the primary fix — hides real signal.
- **B. Use `adjusted_close` where present.** Fixes the SPLIT case correctly and for free
  (the column already exists) [S1: AMD_US_ohlcv.csv header has adjusted_close]. Does NOT
  help forex `value`-only files (MXNZAR has no ohlcv adjusted column) — so insufficient
  alone.
- **C. Plausibility filter reusing `runtime/data_integrity.py`** (Hussain-ruled outlier_sigma
  gate, open item #47) — flag bars beyond N-sigma of the series' own log-return
  distribution; measure on the cleaned series and DISCLOSE the count [S1: data_integrity
  ._check_plausibility read in-repo; inventory flagged it — the estate already owns this].
- **D. Refuse-and-gate**: emit "unreliable — dirty series" instead of a number when a
  series has implausible bars. Honest, but throws away recoverable measurements.

## Winner (improvised — combine, reuse what exists)
**B + C + honest disclosure**: prefer `adjusted_close`; then filter bars whose log return
is beyond a robust bound (median ± k·MAD, k a priori 8 — robust to the very outliers we're
removing, unlike sigma which they inflate); measure on the cleaned series; emit
`net_basis` stating how many bars were dropped and whether adjusted prices were used. A
series still implausible after cleaning emits an honest gate (D as the fallback), never a
number. Reuses `adjusted_close` and the plausibility *idea* from data_integrity; adds the
MAD bound because sigma is not robust to the outliers being detected (break-test of C).

## Break-test of the winner (lie/die/drift)
- **Lie**: a real 45% crypto day gets dropped as an outlier → understated net. Guard: MAD
  bound at k=8 keeps genuine fat tails; the drop count is disclosed so a large count is
  visible, not silent. MC asserts plausible strategies' net moves <5% after the fix.
- **Die**: a series that is ALL noise → everything dropped → measure refuses with a gate.
- **Drift**: a new vendor with a different glitch shape. Guard: the MC test runs over the
  whole live strategy population each time, so a new dirty series fails the bound test.

## MC method (before implementation)
`scripts/mc_net_metric.py` (seed 20260916): (i) run the FIXED metric over every registered
strategy; assert no |net| exceeds a sane ceiling (say 100,000% — generous) and that the 6
known-broken ones drop below it; (ii) synthetic series with a planted split (2:1) → assert
adjusted path recovers the true return within tolerance; (iii) synthetic clean series with
one planted glitch bar → assert it is dropped and net matches the glitch-free curve.
Scenario cross-check: the research covered splits (B), data glitches (C), and legit fat
tails (break-test) — the MC's three arms cover exactly those three.
