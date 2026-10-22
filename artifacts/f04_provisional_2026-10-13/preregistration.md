# F04's provisional readings — the break tests owed (pre-registration, 2026-10-13)

Written BEFORE `scripts/mc_f04_provisional.py` ran. Its sha1 goes into
`prereg_sha1.txt`. No decision line moves after a result is seen; a line found
wrong is recorded as wrong, never re-cut. Asked by Hussain after the fold
(addendum 694): readings R-F04-2, -3, -5, -7 and the VRP threshold had been
applied without a break test.

## B1 · R-F04-2 / R-F04-3 — the six new families' shapes and themes (real data)

For each new family on instruments in its OWN scope (`family_scope`), the 0/1
position series of the candidate, over each instrument's history up to its
feed's last date. Compared on the same instrument with the theme anchors:
momentum = {ts_momentum, breakout, ma_cross}, short_term_reversal =
{stretch_reversion, rsi_reversion}, seasonality = {seasonality}.

- THEME: the mean phi (position correlation) with each theme's anchors,
  instrument-averaged, with a cross-instrument se.
  - CONFIRMED where the assigned theme's mean phi is the highest and > 0.10.
  - REASSIGN where another theme's mean phi exceeds the assigned by > 2 se.
  - DISTINCT where every mean phi is < 0.10 — the data cannot place it near any
    existing theme, which is what an own-theme family (low risk, liquidity,
    regime-fragility) SHOULD read.
  - **ESCAPES THE CAP** where a family assigned an own theme reads mean phi >=
    0.50 with momentum or reversal — it is a disguised variant of a capped theme.
    0.50 is chosen a priori as the level at which addendum 533's within-theme
    correlation (0.70 simulated) is half-reached.
- SHAPE BIAS: at each entry (0 -> 1), the sign of the instrument's own
  trailing 20-bar log return. A continuation shape must enter after a rise
  more often than not, a reversion shape after a fall: binomial p < 0.05 in
  the declared direction CONFIRMS, p < 0.05 the other way CONTRADICTS,
  otherwise UNDETERMINED. A `by_rule` shape records only.

## B2 · R-F04-5 — does the cap govern re-asks, or only the first pass? (simulation)

A theme of k = 8 variants with equicorrelated statistics (rho = the measured
mean within-theme correlation, 0.45). R = 6 re-asks, each a new holdout block.
Policy A (shipped): only the pair is looked at in every block. Policy B (the
other reading): all 8 continue. Each look passes at the per-cell Sidak bar for
the k spawned (A: 2, B: 8). Addendum 642: a variant judged and FAILED is never
passable again, so a look counts only while the variant is unjudged; a
fraction u of looks reach judgement (u = 0.30, chosen a priori as the
estate's order of magnitude: 5,857 judged of ~20,000 progress outcomes that
reached a screen or beyond). Worlds: null; one edge variant (z-shift 2.5 per
judged look); 2,000 reps, seed 20261013.
DECISION D-B2: A stays if its family-wise false pass over R blocks is lower
than B's by more than 2 se, OR B's power advantage is smaller than its FWER
cost. Otherwise the reading flips to first-pass-only and the loop changes.

## B3 · the VRP threshold (planted outcomes on the real regressor)

The real regressor: SPUS's own 21-day realised variance and the live VIX,
VRP_t as `r_vrp_timing` computes it. Outcomes are SYNTHETIC — daily returns
r_t = mu + b * z(VRP_{t-1}) + e_t, with e drawn by stationary block bootstrap
(block 21) from SPUS's own demeaned returns, b set so that the 63-day
predictive R^2 is 0 (null), 0.02 or 0.07 (BTZ's 6.82%). No real forward
return is read, so this is no look at the hunted instrument.
Thresholds: above zero; above the trailing 252-bar MEDIAN (shipped); above the
trailing 67th percentile (top tercile). Same 63-bar hold. Judge: the loop's
own screen — in-market mean minus out-of-market mean, one-sided t at 5%.
400 reps per world, seed 20261013.
DECISION D-B3: the median stays unless another threshold has higher power
at BOTH R^2 = 0.02 and 0.07 by more than 2 se while its null false rate is
<= 0.05 + 2 se.

## B4 · R-F04-7 — is any grid a search space? (code audit, static)

Every reader of `GRIDS[...]` in `adaptive_apex/`, `scripts/` and `tools/` is
classified by its own code: CANDIDATE (reads `[1]` only), COMPARISON (the
whole grid as the SPA model set or deflation basis), or SELECTION (an argmax
over grid points by a performance score). The clause "grids retired as search
space" holds iff no PRODUCTION path (the creation loop, the library run, the
tester's T0/T1/T2, the paper book) is SELECTION. Research and planted-control
scripts are listed, not judged.
