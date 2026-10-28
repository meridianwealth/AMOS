# CL-410 — a series' CLOCK, read per period, and the join that respects it — PRE-REGISTRATION

Written 2026-10-27 by session adaptive-apex-oneclick-prod-8a BEFORE any code of the
build or of the gate `scripts/mc_cl410_series_clock.py`. Its SHA-1 (LF bytes) is
declared in `prereg_sha1.txt` beside it; the gate refuses on a mismatch.

## The question

A daily file is ON A CLOCK: the date it stamps a bar with, against the trading day
the bar summarises. Measured on our own cache (station 1, 2026-10-27): for the FX
crosses the vendor's DAILY file is the outlier (the 1h file agrees with the cross's
USD legs at lag 0) and its clock CHANGES over history (CHFZAR, CHFSGD, EURZAR,
GBPZAR: lag 0 every year to 2010, lag -1 every year from 2011). The CL-410 row read
one lag per symbol over the 1h window only, and read the argmax of three
correlations even where all three are noise (all seven of its "+1" readings and
eight of its nine crypto readings).

## The reading under test (arm K2, the build)

Unit: a CALENDAR QUARTER of the daily file. Anchor: the series' own intraday bars
compounded per UTC day (`anchor='intraday'`), or, for an FX cross with both USD legs
cached and no intraday in the quarter, the triangulation of the legs' daily files
(`anchor='triangulation'`). For each quarter, the Pearson correlation r(l) of the
daily file's close-to-close return dated D with the anchor's return dated D+l, l in
{-1, 0, +1}; n = the pairs at the best lag.

Verdict, in order (every constant chosen a priori, reasons stated):

1. UNMEASURED when n < N_MIN = 60 (the estate's aligned-observation floor,
   `tail_correlation`, R-CL-25).
2. UNRELATED when max r < R_MIN = 0.5. Basis, derived from data: on our cache an
   aligned daily against its own intraday reads 0.82 to 0.998 at its lag, and the
   unrelated pairs read at most 0.18 at every lag; 0.5 is between with room both
   sides.
3. MIXED when the MONTHS of the quarter with at least M_MIN = 15 pairs do not all
   share the quarter's best lag (argmax per month, no test) — a clock that changed
   inside the quarter. Chosen a priori instead of a "second lag above a threshold"
   rule, which a clock a few hours off (16:00 New York against a UTC-day anchor)
   trips legitimately.
4. MIXED when the best lag b does not beat the runner-up s by the dependent-
   correlation test of Meng, Rosenthal & Rubin (1992) at one-sided ALPHA = 0.001
   (an ambiguous quarter is HELD, never resolved to the nearer lag).
5. otherwise ALIGNED (b = 0) or OFFSET(b).

The join (arm J2): only an OFFSET quarter's dates are moved, by -b days; a moved
close landing on a Saturday or Sunday is dropped (kind 'close') or its return is
compounded into the next weekday (kind 'return'); MIXED, UNRELATED and UNMEASURED
dates are HELD — returned with their reason, never silently dropped; two rows landing
on one date are both held ('collision').

## Arms

* K0 — the CL-410 script: one lag per symbol, argmax of the three correlations over
  the whole anchor window, no threshold, no test (`scripts/measure_series_clock.py`
  `clock_offset`, imported, not copied).
* K1 — the build's rule with the YEAR as the unit (sensitivity arm).
* K2 — the build.
* Joins: J0 naive (vendor dates as stamped); J1 relabel by K0's lag over the whole
  series; J2 the build's join; J3 the CONTRARY, Dimson (1979) aggregated
  coefficients — the sum of the cross-correlations at lags -1, 0, +1 — which needs
  no relabel and yields a number, not a dated series.

## Worlds (seeds fixed: 20261027, 7, 410; 200 worlds per scenario per seed)

Hourly returns for two assets over 1,600 calendar days, Student-t(4) innovations
scaled by GARCH(1,1) (omega 0.05, alpha 0.08, beta 0.90), cross-correlation rho drawn
uniformly in [-0.8, 0.8]; weekend hours carry 2% of a weekday hour's variance except
Sunday 21:00-24:00 UTC (full); intraday hourly volatility follows a U-shape
(a priori: London-New York overlap twice the Asian hours). Asset B's daily is
ALIGNED at 21:00 UTC (17:00 New York, summer) always. Asset A's daily:

* S-ALIGN: close 21:00 UTC labelled by its own date, weekdays only.
* S-NY16: close 20:00 UTC labelled by its own date (a clock hours off, NOT a date
  offset; must read ALIGNED).
* S-OFF: close 00:00 UTC labelled by the date that midnight begins (the real
  crosses), with Saturday, Sunday and Monday rows as the vendor writes them.
* S-BREAK: S-ALIGN until a break day drawn uniformly in the middle half, S-OFF after.
* S-HALF: close 12:00 UTC labelled by its own date (half a day: genuinely
  ambiguous; must never be relabelled).
* S-UNREL: A's daily from an independent path (must read UNRELATED).
* S-AUTO: S-OFF with lag-1 autocorrelation 0.10 in A's daily returns.
* S-SPLIT: S-ALIGN with one 2:1 step in the daily file only (the .US split shape).
* S-SHORT: S-OFF with only 40 pairs in each quarter (must read UNMEASURED).

## Invariants (pass/fail; every one must hold on every seed)

* I1 (no false move): over S-ALIGN, S-NY16, S-SPLIT and S-HALF quarters, K2 reads
  OFFSET in at most 0.5% of quarters.
* I2 (power): over S-OFF and S-AUTO quarters with n >= 60, K2 reads OFFSET(-1) in at
  least 99%.
* I3 (honest hold): over S-UNREL K2 reads UNRELATED in at least 99% of quarters and
  OFFSET in none; over S-SHORT UNMEASURED in every quarter.
* I4 (a break is held, not guessed): in S-BREAK, of the dates K2's join moves, at
  most 1% are dates before the break (moved wrongly), and the break's own quarter is
  never moved whole.
* I5 (the join): the RMSE of J2's correlation against rho over S-OFF and S-BREAK is
  below J0's AND below J1's, and on S-ALIGN J2 equals J0 exactly (no date moved).
* I6 (the contrary is answered): J2's RMSE is not worse than J3's by more than 0.02
  on S-OFF, S-ALIGN and S-BREAK. (J3 is NOT adoptable as the join in any case: it
  produces no dated series, and every consumer — g4's tail correlation, ERC sizing —
  needs aligned observations; it is the bar J2 must not fall far short of.)
* I7 (determinism): the same seed twice gives byte-identical results.

Plants (each must turn the gate RED): P-argmax (K0's rule in place of K2's —
breaks I3 or I1); P-nomonths (step 3 removed — breaks I4); P-notest (step 4
removed — breaks I1 on S-HALF); P-dropheld (held dates silently dropped instead of
returned — the build's own accounting check fails); P-shiftall (the whole series
moved by the newest quarter's lag — breaks I4). Twin: S-ALIGN alone, every arm
agrees and no date moves.

## Sensitivity, reported and deciding nothing

R_MIN 0.4 and 0.6; ALPHA 0.01; K1 (year unit) against K2 on S-BREAK: the share of
dates held.

## Live leg (real data, recorded, decides the gate only if it cannot run)

On the cache as it is: K2's reading for every symbol with a daily file and either
anchor; the count per verdict; and, on the quarters both anchors cover (2020-10 on),
the share where intraday and triangulation verdicts agree (an independent check of
the reading on real data; reported, not a pass condition). Also the live ibkr book's
`capital_framework.instrument_risk` correlations with and without the build's join
(recorded for the ruling; the build does not wire it).

## Amendment 1 — 2026-10-27, same session, BEFORE any code of the build or the gate

Written after the graded literature returned (`research/R-CL410-series-clock.md`
§2) and before a line of `series_clock.py` or the gate existed; the first sha
(c656a5da) is superseded by the one in `prereg_sha1.txt`, both recorded there.

* Step 4's test is STEIGER (1980) Z1* — z-transformed difference of the two
  correlations sharing the daily return, with the Pearson-Filon covariance under
  the pooled correlation — at the same one-sided ALPHA 0.001. Steiger was read from
  source; Meng, Rosenthal & Rubin (1992) only at the abstract, so it shapes nothing.
* I8 (the test's size, measured because no closed-form test of this kind is robust
  to every non-normality): on a NULL world with the two lags tied by construction
  (S-TIE: A's daily is the equal-weight mix of the UTC day D and D-1 returns, t(4)
  GARCH innovations), step 4 rejects in at most 1% of quarters (ALPHA 0.001; an
  inflation up to tenfold is tolerated as the hold still catches most of it, and the
  rate is reported). If I8 fails, the gate is RED and the test is replaced by a
  moving-block bootstrap (block 5 days) before adoption.
* J4, the CONTRARY arm that IS read from source (Forbes & Rigobon, NBER 7267): the
  correlation of rolling two-day returns over the vendor dates, no relabel. J3
  (Dimson's sum) stays as a computation; its source was not read and it shapes
  nothing. I6 now reads: J2's RMSE is not worse than min(J3, J4) by more than 0.02
  on S-OFF, S-ALIGN and S-BREAK.
* S-LEGOFF (anchor circularity): A is a cross whose quarter has NO intraday and is
  read by triangulation, where one USD leg's daily is itself on the 00:00 UTC clock.
  I9: K2 never reads ALIGNED there with the cross on S-OFF — it reads OFFSET only if
  the relative clock is -1, else MIXED; the anchor is NAMED on every period.
* B's close follows New York daylight saving (21:00 UTC in summer, 22:00 in
  winter). The residual 2-3 hour gap that remains after a whole-day relabel is
  REPORTED as J2's attenuation against rho on S-OFF (Burns, Engle & Mezrich 1998);
  it is a stated LIMIT, not a pass condition.

## Amendment 2 — 2026-10-27, same session, after the module's first READ OF REAL DATA and BEFORE any line of the gate

Found by running the reader on the cache (no simulation had run): CHFZAR read
UNMEASURED in every Q1 and Q4 and OFFSET(-1) in every Q2 and Q3. Cause, read from
the files: the FX week opens Sunday 21:00 UTC in US summer and 22:00 UTC in winter,
and in winter the 1h file has NO Sunday bar, so a Monday-stamped daily row has no
anchor day at lag -1; a winter quarter forms 52-56 pairs (2024Q1: 52 at -1, r 0.894)
against N_MIN 60. The floor was the error: 60 is g4's tail-correlation floor, and
`stats/alignment.py` itself says no caller should inherit a floor chosen for a
different quantity.

* N_MIN becomes 40, the estate's floor for THIS question
  (`series/fx_vendor_compare.MIN_DAYS`, "two trading months", the clock of the
  vendor's FX daily candle), and above Steiger's own "with confidence when sample
  size exceeds 20" (p.247).
* S-SHORT becomes 25 pairs per quarter (must read UNMEASURED); I2's power condition
  reads n >= 40.
* The simulated weekend follows the real one: in US winter weeks there is no Sunday
  bar in A's intraday and no weekend daily rows; in summer weeks the Sunday
  21:00-24:00 UTC hours trade and the offset daily writes Saturday rows.
* The live leg reports, per symbol, the quarters UNMEASURED by the floor, so the
  next floor error is visible on real data rather than found by accident.

## Amendment 3 — 2026-10-27, same session, after ONE quick run (seed 7, 10 worlds per scenario; RED) and before any other

What that run showed, and which owner each failure was:

* BUILD (I1 on S-HALF, 14 of 180 quarters OFFSET; I9, 2 ALIGNED): with the
  pre-registered U-shape a 12:00 UTC close puts about 64% of its variance on the
  previous UTC day, so step 4 rightly finds lag -1 beats 0 — and a whole-day relabel
  of a half-day clock is what Burns, Engle & Mezrich (1998) say a shift cannot
  represent. The build gains step 4b: an OFFSET reading moves dates only when the
  best lag carries at least D_MIN = 0.80 of the explained variance,
  r_b^2 / (r_b^2 + r_s^2); below it the quarter is MIXED (held). Chosen a priori
  from the estate's precedent for this question (`series/fx_vendor_compare.MIN_WIN`,
  "four days in five"); the real crosses read about 0.98, the half clock 0.64.
  Step 4b applies to OFFSET only: an ALIGNED reading moves nothing, so a partial
  dominance there changes no date.
* GATE (I3, 94%): the only non-UNRELATED quarters were each world's final PARTIAL
  quarter (n < 40), which the pre-registered order reads UNMEASURED first; I3 as
  written contradicted that order. I3 now counts quarters with n >= N_MIN, as I2
  does. The partial quarters are reported.
* GATE (plants P-shiftall, P-nomonths not RED): I4 read which dates moved from
  `lag_on`, not from what `align` moved, so a plant inside `align` was invisible
  to it. `align` now returns its moved keys and I4 reads them. I4's "the break's own
  quarter is never moved whole" is read STRICTLY: a quarter that contains the break
  day is never read OFFSET.

Nothing else changes. Seed 7 has been seen at 10 worlds; seeds 20261027 and 410
have not been run at all.

## Amendment 4 — 2026-10-27, same session, after the second quick run (seed 7, 10 worlds; RED) and before any other

* BUILD — step 4b's statistic was mis-derived in amendment 3. For returns summed
  over hours, the correlation of a bar with an anchor day is the share of the
  bar's variance that overlaps that day (r = overlap / total, not its root), so the
  share carried by the best lag is r_b / (r_b + max(r_s, 0)); squaring exaggerates
  dominance (S-HALF quarters read 0.85-0.97 squared, against the 0.64 the rule
  exists to refuse). D_MIN stays 0.80; only the formula is corrected to what its
  own stated purpose — "the share of the explained variance" — requires. The real
  crosses read 0.885 (CHFZAR 2024Q2: 0.9446 against 0.1233) and above.
* GATE — amendment 3's STRICT I4 ("a quarter containing the break day is never
  read OFFSET") is a FALSE INVARIANT. Demonstrated on the run: the four break
  quarters read OFFSET held 1, 3, 9 and 11 pre-break pairs of 64-87, and a break
  on a quarter's first data day makes the whole quarter post-break, so OFFSET is the
  correct verdict there and the strict reading would call it a violation. I4 is
  read at the reader's stated RESOLUTION: the quarter containing the break is read
  OFFSET only when fewer than M_MIN (15) of its pairs are pre-break; the
  wrongly-moved share condition (at most 1% of moved dates) is unchanged. The
  dates a break quarter can move wrongly — at most M_MIN - 1 — are a stated LIMIT.

Seed 7 has been seen twice at 10 worlds. Seeds 20261027 and 410 have still not
been run.

## Amendment 5 — 2026-10-27, same session, after the third quick run (seed 7, 10 worlds; RED) and a real-data refusal count, before any full run

* BUILD — step 4b's statistic is corrected a second time, from amendment 4's own
  derivation: if r = overlap / total, then r_b ALONE is the share of the bar's
  variance on the best day. Amendment 4's ratio r_b / (r_b + r_s) brought the
  runner-up's sampling noise in: on S-OFF the best lag read 0.99 and a
  non-overlapping lag 0.30-0.38 by chance (n about 52, t(4) GARCH), so clean offsets
  were held (I2 fell to 93.9%). Step 4b now reads r_b >= D_MIN (0.80, unchanged).
* BUILD — step 4b's SCOPE: it applies where a verdict ACTS — an OFFSET (it moves
  dates) or any verdict on the TRIANGULATION anchor (a derived, relative clock: I9).
  An ALIGNED reading on the series' own intraday anchor moves nothing and is exempt.
  Measured on the real cache before choosing: applying it to every verdict would
  hold 878 of 10,462 aligned FX quarters (8.4%; the vendor's FX daily is another
  feed than its intraday, addendum 818), gaining nothing; the scoped rule holds
  196 of 2,070 FX OFFSET quarters (9.5%) instead of moving them on weak evidence.
* Unchanged: every invariant, threshold, scenario and seed. The two unseen seeds
  (20261027, 410) are run next at the full 200 worlds, then seed 7 at full size.

## Amendment 6 — 2026-10-27, same session, after a redundancy count, before any full run

The fourth quick run (seed 7, 10 worlds) held every invariant but P-nomonths was not
RED. A direct count — seed 20261027, 200 worlds of S-BREAK, S-OFF, S-ALIGN and
S-NY16, the build against the build without step 3 — found step 3 changes 31 break
quarters to MIXED (without it 20 read ALIGNED with post-break dates left unmoved and
11 read OFFSET) and holds 6 quarters elsewhere. So the step works and I4 cannot see
it: I4 counts dates moved WRONGLY and never a break quarter LEFT whole.

* GATE — I4b, the mirror of I4 (stricter, never looser): the quarter containing the
  break is read ALIGNED only when fewer than M_MIN (15) of its pairs are post-break.
  P-nomonths must break I4 or I4b.
* The redundancy count read seed 20261027's S-BREAK, S-OFF, S-ALIGN and S-NY16 worlds;
  that seed is no longer unseen for them. Seed 410 has never been run.

## Amendment 7 — 2026-10-27, same session, before any full run: the anchor's DAY is the series' ruled close

Found on the real cache (this session: 15 `.AU` quarters read OFFSET(-1)) and
measured independently by session prod-49 (884 symbols, read-only: ASX median r 0.646
at a UTC-midnight window, 0.985 at 07:00 UTC). The ASX session opens at 23:00 UTC in
Australian summer, so a UTC-day anchor splits its trading day across two dates and
`align` would MOVE aligned AU dates a day wrongly. The anchor's day was the defect.

* BUILD — the intraday anchor compounds the 1h bars whose CLOSE (key + 1 h) falls in
  (close(D-1), close(D)], one window per calendar day D, where close is the series'
  RULED close: `.FOREX` -> `series/fx_day.day_end_utc` (17:00 New York, ruled in
  addendum 768); a suffix in `data_vendors/bar_completeness.EQUITY_SUFFIX_VENUE` ->
  that venue's `session_calendar` `bar_close_utc`; `.CC` and every other suffix ->
  00:00 UTC of D+1. No hour is estimated; DST moves the close by construction.
* GATE — the simulated A and B are FX and their anchor uses the same rule (17:00 New
  York). New scenario S-SESSION: a venue whose session runs 23:00-05:00 UTC, aligned
  at its own close and labelled by the close's date, read through the `.AU` rule.
  I11: K2 reads ALIGNED in at least 99% of its quarters with n >= N_MIN and OFFSET in
  none. (Under the UTC-day anchor it would fail; it is added before the build is run
  on it.)
* Seeds unchanged; 410 never run.

## Amendment 8 — 2026-10-27, same session, after the FULL runs of seeds 7 and 20261027 (200 worlds; both RED); seed 410 has still never run

The full runs failed at small rates that 10 worlds could not show. Every invariant,
threshold and seed below is unchanged except where named.

* BUILD (I4 / I4b: 2 and 2, then 0 and 4 break quarters of 200 read whole). Every
  case put the break inside the quarter's first or last calendar month with 15-21
  minority-side pairs, which a month that the majority still wins cannot show. A
  single break always leaves its minority at an EDGE of the quarter, so step 3 gains
  two windows: the quarter's first M_MIN and last M_MIN dates must also read the
  quarter's best lag (argmax with at least M_MIN pairs, as for a month).
* BUILD, A DROP (I9: 4 and 5 ALIGNED of 3,600 S-LEGOFF quarters). Not fixable by any
  reader: when the offset leg dominates a quarter's variance, a triangulation built
  from it matches the cross at lag 0, and the legs' own clocks are unmeasured before
  the 1h history (on the real cache EURUSD itself read OFFSET 2020Q4-2022Q3). The
  triangulation anchor no longer decides a verdict: a quarter it alone could read is
  UNMEASURED, its triangulation reading named in the reason. Stated cost: a cross's
  history before its 1h file is held.
* GATE (I5 on 20261027: max |J2 - J0| 0.024 > 0.02 on S-ALIGN with no date moved).
  "J2 equals J0 exactly (no date moved)" contradicts the pre-registered holds — the
  same defect amendment 3 fixed in I3: J2 holds each world's partial quarters, J0
  does not. I5's S-ALIGN clause now compares J2 with J0 computed on the SAME dates J2
  keeps, EXACTLY (to 1e-12) — stricter than the 0.02 the gate first carried — and
  still requires no date moved.

Seeds 7 and 20261027 are now SEEN at full size; seed 410 is the one unseen seed and
decides. All three are re-run and recorded.

## Amendment 9 — 2026-10-27, same session, a correction to amendment 8, before any run of amendment 8's build

Amendment 8 says seed 410 "has still never run". That is FALSE: its process ran to
completion under amendment 7's build and wrote its record (its console capture was
lost, which is why it was read as not run). Read now: RED, with the same three
failures as seeds 7 and 20261027 (I4 1, I4b 4, I9 5 ALIGNED of 3,600; every other
invariant held, 5 of 5 plants RED, twin GREEN). So every pre-registered seed is SEEN.
The record is kept under `seen_runs/` beside the other two.

* A NEW FRESH SEED, 271027, is fixed here before amendment 8's build has run on any
  seed; it decides the gate. Seeds 7, 20261027 and 410 are re-run and recorded as
  seen.
* Live leg of that run, recorded as evidence and deciding nothing: where both anchors
  measure (the 1h window), the intraday and triangulation verdicts agree on 2,077 of
  2,079 quarters. Amendment 8's drop stands: the agreement is measured where the legs'
  clocks are known and says nothing of the history where they are not, which is the
  only place the triangulation anchor was ever used.

## Amendment 10 — 2026-10-27, same session, amendment 8's windows made exact, before any run of its build

* A head or tail window is the dates from that edge of the quarter until the best lag
  has M_MIN pairs (M_MIN dates alone form fewer pairs at lag -1 in a winter quarter,
  where the 1h file has no Sunday bar, and the window would be skipped exactly where
  it is needed). A month or window is READ when the best lag and at least one other
  lag carry M_MIN pairs there; before, all three were required, which skipped every
  winter month at lag -1 or +1. Nothing else changes; seed 271027 decides.
