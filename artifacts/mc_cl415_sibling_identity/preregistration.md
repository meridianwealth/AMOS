# CL-415 — one symbol's daily and 1h files: the same instrument? (pre-registration)

Written 2026-10-28 by session adaptive-apex-oneclick-prod-c5, BEFORE any line of
`adaptive_apex/series/sibling_identity.py` or `scripts/mc_cl415_sibling_identity.py`.
Its SHA-1 (LF bytes) is the first token of `prereg_sha1.txt`; the gate refuses
on a mismatch. Amendments are appended below, dated, each naming whose defect
it fixes; nothing above the amendments is edited.

## What was SEEN before this was written (disclosed, so the reader can discount it)

Station 1 measured, whole-file, every cached symbol with a daily and a 1h file
(916): the median |log(daily / 1h-at-ruled-close)| ("level") and the tracking
ratio median |dL| / median |r_daily| ("track"), each at lags -1, 0, +1. The
lines below were chosen with that whole-file table in view. The PER-QUARTER
behaviour — the unit the build reads — was NOT measured before this file.

## The statistic (one calendar quarter of the daily file, the unit of `series_clock`)

For a daily date D and lag l in (-1, 0, +1): L(D) = ln(daily(D) / h(D + l)),
h(X) the close of the last 1h bar whose close time is at or before the series'
RULED close of day X (`series_clock.anchor_close_utc`), within 6 hours of it.
Per quarter and lag, over the quarter's dates that form an L:

* level(l) = median |L|
* track(l) = median |L(D_i) - L(D_{i-1})| / median |ln(daily(D_i)/daily(D_{i-1}))|,
  over consecutive dates of the kept set (None where the median move is zero)

## The verdict per quarter, in order

1. UNMEASURED when no lag forms N_MIN = 40 L values (the estate's floor for a
   question on this pair, `series_clock.N_MIN`, itself
   `series/fx_vendor_compare.MIN_DAYS`).
2. The asset class decides which evidence is admissible:
   * NO corporate actions (`.CC`, `.FOREX`): the two files are the same
     price in the same unit, so a level gap is evidence.
     CONTRADICTED at lag l when level(l) > ln 3 (`data_defects.IDENTITY_MAX_RATIO`,
     addendum 226: the estate's existing line for "is this the same
     instrument's price"), or when level(l) > 0.10 AND track(l) > 1.0.
   * corporate actions possible (every other suffix): the daily file is
     ADJUSTED and the 1h file is not (EODHD's intraday is split-unadjusted),
     so a level gap is NOT evidence; CONTRADICTED at lag l when track(l) > 1.0.
3. CONSISTENT when at least one measured lag is not contradicted (identity at
   SOME clock: which clock is `series_clock`'s question, not this one's);
   otherwise CONTRADICTED.

Lines, each with its basis (R1):
* ln 3 — `IDENTITY_MAX_RATIO`, a priori (addendum 226), reused, not re-chosen.
* 0.10 — chosen a priori from the contrary source: Alexander & Dakos (2020)
  measure cross-venue end-of-day differences for minor coins "more than 10%";
  a gap below that is never evidence of a different asset.
* 1.0 — chosen a priori between the two theoretical regimes: for the SAME
  asset, dL is timing and rounding noise smaller than the daily move (track
  well below 1); for two independent assets of equal volatility dL = r1 - r2
  and track -> sqrt(2) = 1.41.

## The witness: which file is the instrument

Where a quarter is CONTRADICTED, the reader names a witness when one exists,
never a guess:
* VENUE: the venue reference snapshot (`data/cache/kraken_reference_prices.json`,
  `fetched_on`) against each file's close on the snapshot date (the nearest
  earlier bar within 3 days). A file within `IDENTITY_MAX_RATIO` of the
  reference while the other is not is WITNESSED.
* Otherwise NONE: which file is wrong is UNDETERMINED and both are held.

## Station 1

A new data-gate check `sibling_identity` (`kind: DEFECT`, line 0, compare
above, gap DEFECT_REFETCH), value = the number of CONTRADICTED quarters inside
the judged series' span, EXCLUDING quarters where the witness names the judged
file as the instrument. Judged files: interval 1d -> the daily file, 1h -> the
1h file; any other interval reads None ("the pair measured is daily vs 1h").
It enters SHADOW (CL-39 sub-ruling 1); promotion is a separate act that
carries the three pieces of evidence.

## Scenarios (simulated, 1,600 calendar days from 2019-01-07, 1h bars)

* T-SAME-CC: one 24/7 asset, daily = 1h close at 00:00 UTC (GARCH(1,1) hours).
* T-SAME-FX: one 24/5 asset, daily = 1h close at 17:00 New York, rounded to 3
  significant figures (the JPY-cross grid).
* T-SAME-EQ: one session asset, daily ADJUSTED by a 3:1 split and four 2%
  dividends, 1h unadjusted, daily close = closing auction (1h last bar plus a
  N(0, 0.3 sigma_day) auction move).
* T-PEG: a pegged asset (daily sigma 2 bp, 1 bp grid), daily and 1h the same.
* T-OFFSET: T-SAME-FX with the daily stamped one day late.
* P-COLLIDE: the daily file is a DIFFERENT asset (independent GARCH path,
  level 10^-3 of the 1h asset's), the 1h the real one.
* P-COLLIDE-CORR: a different asset correlated 0.6 with the real one, level
  within ln 3 of it (the hard case: GMT-like).
* P-PARTIAL: a collision only in the second half of the overlap.
* P-UNIT: daily = 1h x 1000 on a no-corporate-action class.

## Invariants (all must hold on every seed)

* I1 clean false alarms: on T-SAME-CC, T-SAME-FX, T-SAME-EQ, T-PEG and
  T-OFFSET, the share of measured quarters CONTRADICTED is at most 0.5%.
* I2 power: on P-COLLIDE, P-UNIT, at least 99% of measured quarters
  CONTRADICTED; on P-COLLIDE-CORR at least 90%.
* I3 locality: on P-PARTIAL, at least 95% of measured second-half quarters
  CONTRADICTED and at most 0.5% of first-half quarters.
* I4 witness: on P-COLLIDE with a venue reference equal to the 1h asset's
  close, every CONTRADICTED quarter names the 1h file WITNESSED; with no
  reference, none names a witness.
* I5 station 1: on P-COLLIDE the check breaches for the daily file and not for
  the witnessed 1h file; on T-SAME-* it breaches for neither.
* I6 accounting: every quarter of the daily file carries exactly one verdict.
* I7 determinism: the same seed twice gives byte-identical results.

## Plants (each must turn the gate RED) and the twin (must stay GREEN)

* PL-nolevel: the level route removed (only track decides) -> breaks I2 on P-UNIT.
* PL-notrack: the track route removed -> breaks I2 on P-COLLIDE-CORR.
* PL-levelforequity: level admitted for equities -> breaks I1 on T-SAME-EQ.
* PL-onelag: only lag 0 read -> breaks I1 on T-OFFSET.
* PL-wholefile: one verdict for the whole file copied to every quarter -> breaks I3.
* Twin: T-SAME-CC alone under the build, every quarter CONSISTENT.

## Live leg (our own stores)

The reader over every cached symbol holding both files. Reported, not a pass
condition, except: (L1) no symbol whose whole-file station-1 reading was
same-asset (level within 0.10 on `.CC`/`.FOREX`, or any equity with whole-file
track <= 0.75) may carry more than 1 CONTRADICTED quarter in 20 — a breach is
a false alarm on real data and fails the gate; (L2) every crypto symbol the
whole-file table read as a collision (22) must carry at least one CONTRADICTED
quarter.

Seeds: fixed 7, 11, 415; fresh 281028 (fixed here, never run before this file).
200 worlds per scenario per seed.

## Amendment 1 — 2026-10-28, BEFORE the gate was written or run (fixes the BUILD's premise)

Defect, found on the live leg by the reader's first smoke run (L1's own
criterion): SMCAY.US (whole-file track 0.74, inside L1's scope) read 3 of 23
quarters CONTRADICTED, and DIFTY.US 8 of 19, with level CONSTANT across those
quarters (DIFTY 1.78-1.84) — the same instrument. Mechanism, read from the
files: the 1h last print of an illiquid ADR is a bid-ask bounce (DIFTY: 18 bars
a week alternating 23.00 / 23.25 / 24.25), so one day's dL measures the bounce
(Roll 1984), which exceeds the daily move. The premise "the same asset tracks
well below 1" is false where print noise exceeds the daily move.

Change (one, to the track statistic only): track is read over K = 5 kept
dates, track(l) = median |L(D_i) - L(D_{i-5})| / median |ln(daily(D_i)/daily(D_{i-5}))|.
Basis: a priori from variance-ratio reasoning (Lo & MacKinlay 1988): print
noise does not grow with the horizon and a true divergence grows with its
square root, so the same instrument's ratio falls by about sqrt 5 while two
different instruments still read sqrt 2. K = 5 is one trading week, chosen a
priori; the lines (ln 3, 0.10, 1.0) are unchanged.

Added scenario T-SAME-EQ-ILLIQ: T-SAME-EQ with the 1h close replaced by a
bounce print (true price +/- half a spread of 3%, a fair coin per bar) and
60% of hours without a print (the last print carried). It joins I1.

What is now SEEN: SMCAY and DIFTY's per-quarter readings under the original
statistic. L1 is run unchanged on the amended build; the seeds are unchanged
and none has been run.

## Amendment 2 — 2026-10-28, BEFORE the gate was written or run (fixes the GATE's own invariant and one plant)

(a) I2's P-COLLIDE-CORR clause is a FALSE INVARIANT by the build's own
pre-registered theory: two different assets of equal volatility correlated rho
read track ~ sqrt(2 - 2 rho) = 0.89 at rho 0.6, below the 1.0 line, so the
reader cannot see them and was never designed to. P-COLLIDE-CORR is kept and
its power REPORTED as the stated limit (no pass condition). Added
P-COLLIDE-2X: an INDEPENDENT different asset whose level sits 2x the real one
(ln 2 = 0.69: above the 0.10 floor, below ln 3) — the GMT-like case the
level-floor-and-track route exists for; I2 requires at least 90% of its
measured quarters CONTRADICTED.

(b) PL-onelag is UNFIREABLE under amendment 1 by derivation: on a one-day
offset, lag 0's track over K = 5 dates is ~ sqrt(2/5) = 0.63 < 1.0 and the
level route is untouched, so removing the lag scan moves no verdict a plant
can see. Replaced by PL-k1: the track read over ONE kept date (the original
statistic), which must break I1 on T-SAME-EQ-ILLIQ — the plant that shows
amendment 1 is load-bearing. PL-notrack now targets P-COLLIDE-2X.
The lag scan stays in the build; its value is stated as unmeasured here.

## Amendment 3 — 2026-10-28, after ONE quick run (seed 7, 10 worlds, no live leg); fixes the BUILD

What was run and seen: seed 7 at 10 worlds per scenario under amendments 1-2.
It read RED on I1 (T-SAME-EQ-ILLIQ 41 of 180 quarters CONTRADICTED) and I2
(P-COLLIDE-2X 160 of 180, under 90%). Amendment 1's horizon cured SMCAY but
not a 3% spread on a 1.5%-volatility name: the statistic still divides by the
DAILY MOVE, which is the wrong yardstick.

Change (the track statistic only, its line with it): identity is a question of
whether L is STATIONARY (one instrument plus noise of any kind — a bounce,
rounding, an auction, a clock) or a RANDOM WALK (two instruments, however
correlated). The variance ratio of L itself (Lo & MacKinlay 1988, applied to
L, no denominator from either file):
  track = median |L(D_i) - L(D_{i-K})| / (sqrt K * median |L(D_i) - L(D_{i-1})|)
reads ~1/sqrt K for one instrument and ~1 for two. K = 10 kept dates, chosen
on EXPLORATION seed 99 (never one of the gate's seeds) between K = 5 and
K = 10 by the wider separation. The line, by an a priori rule: the geometric
midpoint of the two theoretical values, sqrt(1/sqrt 10 * 1) = 10^(-1/4) =
0.5623. It replaces 1.0 everywhere the pre-registration says 1.0 for track.
Exploration seed 99 (15 worlds): one-instrument scenarios q95 0.35-0.40, max
0.47 (T-PEG 0.63, protected by the level floor on its class); collisions q05
0.59.

PL-k1 now means the ORIGINAL statistic (one-day dL over the daily move, line
1.0) and must still break I1 on T-SAME-EQ-ILLIQ. P-COLLIDE-CORR stays reported
(exploration median 0.64, so roughly 70% power expected — a limit, stated).
Seeds 11, 415 and fresh 281028 are unseen; seed 7 has been seen at 10 worlds.

## Amendment 4 — 2026-10-28, AFTER the full run under amendment 3 (all four seeds and the live leg seen); fixes the GATE

The full run read: I1, I2, I3, I6, I7 hold on all four seeds (0 contradicted
in 21,200 one-instrument quarters; P-COLLIDE 100%, P-UNIT 100%, P-COLLIDE-2X
96.1-97.1%, P-PARTIAL 1,800 of 1,800 after and 0 of 1,600 before); 20 of 20
plants RED; twin GREEN; P-COLLIDE-CORR 77.1-78.2% (stated limit). RED on I4,
I5 and the live leg. What is wrong with each, and the repair:

(a) I4 / I5 — a FALSE INVARIANT against the pre-registered witness rule itself.
One world per seed (7: 23; 11: 146; 415: 107; 281028: 199) has the planted
collision random-walk to within ln 3 of the real asset on the snapshot date
(seed 7: daily 0.0434, venue 0.1219, 1h 0.1246). The rule says a file is
witnessed only when the OTHER is not within ln 3, so naming none is the rule,
and both files are held. Repair, stricter than before: in a world where the
reference SEPARATES the files (exactly one within ln 3), the 1h file must be
named and the station must breach on the daily file and clear the 1h one; in
a world where it does not, NO file may be named and the station must breach
on both.

(b) L1 — its scope is read from a WHOLE-FILE median, which a collision
covering part of the history passes. Adjudicated one by one from the files:
* APE-USD.CC, 5 of 18 quarters, 2022Q2..2023Q2 at level 6.2-7.5, then 13
  CONSISTENT: the daily file carried another token until mid-2023. TRUE.
* COHR.US, 6 of 23 quarters, 2020Q4..2022Q1, the log ratio drifting
  0.68 -> 1.39, CONSISTENT from 2022Q2: the daily file carries II-VI's
  adjusted history (62.66 on 2021-09-01) and the 1h file Coherent Inc
  (253.47 the same day), the two joined under one ticker at the July 2022
  merger (both 43.11 on 2023-03-01). TRUE.
* AHCHY.US, 1 of 19 quarters (2025Q3, level 0.056, track 0.60): NOT
  adjudicated — a false alarm on real data. It stays in L1, and L1 FAILS on it.
L1 now excludes the adjudicated symbols, named with their evidence in the
gate, and reports the in-scope quarter false-alarm count.

(c) L2 — RED-USD.CC's two files overlap 2025-02-28..2025-04-10 (about 41
days), so no quarter reaches the 40-date floor and every quarter is
UNMEASURED, which is the reader's rule. L2 requires a contradiction only of a
listed collision with at least one MEASURED quarter; RED is named as
UNMEASURED.

The seeds are not changed and no line, statistic or threshold of the BUILD
changes in this amendment.
