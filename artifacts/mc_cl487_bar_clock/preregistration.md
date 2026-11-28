# CL-487 pre-registration: the bar clock of a daily OHLC row

*Written 2026-11-03 by session adaptive-apex-oneclick-prod-e0 (F14#6), before `adaptive_apex/series/bar_clock.py`
and before `scripts/mc_cl487_bar_clock.py` exist. Amendments are appended below with their reason, never edited
in place.*

## What was already looked at (so the reader can discount it)

Before this note, three scratchpad replays were run over the live cache (2026-11-03):

1. The 1h files place every column of a cross's daily row: since 2021 CHFZAR's and CHFSGD's OPEN, HIGH and LOW
   describe the row's own UTC day D, and the CLOSE is the price at about 00:00 UTC of D, which is the close of D-1.
2. A per-YEAR census over all 149 ohlcv files: the range leg below (raw argmax, no test) put US 2680 / 34, CC 427 / 1,
   FOREX 69 / 34 and LSE 30 / 3 years at k = 0 / k = +1; the open leg disagreed with the range leg in 8 crypto years.
3. AR and EDGE on 2025+ rows, raw against close-from-the-next-row: CHFZAR AR 78.96 / 31.07, EDGE 62.22 / 19.98;
   CHFSGD AR 41.50 / 16.76, EDGE 33.31 / 9.35; XAUUSD AR 42.98 / 182.08, EDGE 14.52 / 143.56 (a coherent file made
   incoherent by the shift).

## The question

For each calendar QUARTER of a daily OHLC file: does the row's CLOSE belong to the same bar as the row's OPEN, HIGH
and LOW (COHERENT, k = 0), or does that bar's close sit in the NEXT row (CLOSE_LATE, k = +1)? The close read is the
raw `close` column, never `adjusted_close`, because the open, high and low are raw.

## The rule (every constant with its basis)

For the quarter's rows d that have a previous and a next row in file order:
`r_own(d) = |log C_d / C_prev|`, `r_next(d) = |log C_next / C_d|`, `range(d) = log H_d / L_d`.

1. **UNMEASURED** when fewer than `N_MIN` = 40 rows (basis: `series_clock.N_MIN`, the estate's floor for this
   question's sibling, read from that module, never copied).
2. **Range leg** (any venue): `a = corr(range, r_own)`, `b = corr(range, r_next)`, `x = corr(r_own, r_next)`;
   `z = steiger_z(max, min, x, n)` (Steiger 1980, the function `series_clock` already ships). The leg reads the
   argmax lag when `z >= Z_CRIT` (`series_clock.Z_CRIT`, one-sided alpha 0.001), else it is INCONCLUSIVE.
3. **Open leg** (CONTINUOUS venues only, `fill_convention.venue_class_for`): with `s = pstdev(log C_d / C_prev)`,
   `g_prev = rms(log O_d / C_prev) / s` and `g_own = rms(log O_d / C_d) / s`. The leg reads k = 0 when
   `g_prev < 0.25 <= g_own`, k = +1 when `g_own < 0.25 <= g_prev`, else INCONCLUSIVE. 0.25 is
   `fill_convention.OPEN_ALIGNED_MAX`, derived from data in CL-476 (the empty gap between the two populations),
   read from that module. A SESSION venue's open gap is real price movement, so the leg is not read there.
4. **Months**: every month of the quarter with at least `M_MIN` = 15 rows (`series_clock.M_MIN`) is read by the
   deciding leg alone; if two such months read different lags, the quarter is **MIXED** (a clock that changed inside
   it). An INCONCLUSIVE month is not a disagreement.
5. **Verdict.**
   * CONTINUOUS: both legs conclusive and equal -> that lag. Exactly one conclusive -> that lag. Both conclusive and
     different -> MIXED. Neither -> MIXED.
   * SESSION: the range leg's lag when conclusive. When INCONCLUSIVE -> COHERENT, with the reason "session default".
     Basis (a priori, stated): an exchange session's open, high, low and close are one auction-bounded session by the
     venue's own definition, so for a session venue the null is the coherent bar and only evidence moves it. A
     continuous venue has no session boundary that defines the bar, so it has no null and needs evidence.
   * k = 0 is COHERENT, k = +1 is CLOSE_LATE.

## The join (`coherent_bars`)

A COHERENT quarter's row is returned as it stands. A CLOSE_LATE quarter's row d takes its close from the row dated
d + 1 CALENDAR day (CL-410's unit: a lag is calendar days); when that row is absent (a weekend with no Saturday row) the
bar is HELD with that reason. A MIXED or UNMEASURED quarter's rows are HELD. Nothing is ever silently dropped: the
held dates are returned with their reasons.

## The gate (`scripts/mc_cl487_bar_clock.py`), decided before it is run

* **L1, planted worlds.** A 24-hour 1h price path (seeded), with a spread planted on every print, aggregated into
  daily rows in four worlds: COHERENT continuous; CLOSE_LATE continuous; a SWITCH world that is coherent to a date
  inside a quarter and close-late after; and a SESSION world (an overnight gap, a coherent bar). Seeds 7, 11 and the
  run day's ordinal. Pass: (i) at least 95% of each world's planted quarters read the planted verdict, with the
  switch quarter read MIXED or held; (ii) no COHERENT quarter of a coherent world reads CLOSE_LATE and no CLOSE_LATE
  quarter of a close-late world reads COHERENT (zero wrong ACTIONS; MIXED is not wrong); (iii) on the close-late world,
  AR and EDGE on `coherent_bars` lie within 25% of the planted spread's estimator value on the coherent world, while
  on raw rows they lie outside it.
* **L2, real cache, pinned to this note's day.** CHFZAR.FOREX and CHFSGD.FOREX read CLOSE_LATE in every measured
  quarter from 2011Q2 to 2026Q3 except where MIXED; XAUUSD.FOREX and BTC-USD.CC read no CLOSE_LATE quarter.
* **Plants that must read RED:** the range leg's test removed (argmax only); the shift by FILE row, not calendar day;
  MIXED quarters returned instead of held; one lag per SYMBOL instead of per quarter; the open leg read on a session
  venue; and `ar_spread_from_ohlcv_csv` / `edge_spread_from_ohlcv_csv` reading raw rows.

## What would change the decision

If the real crosses' 2011+ quarters read MIXED in more than one quarter in five, the reader is too weak to act on, and
the estimator readers keep raw rows and say so. That outcome would be recorded, not built around.

## Amendment 1, 2026-11-03, after the first run (recorded before the second)

The first run (scratch record, not kept) read RED on criterion (i) with ZERO wrong actions in every world: the coherent
world read COHERENT in 25-38% of quarters and MIXED in the rest. Diagnosis: the planted world printed once an HOUR
with a 20 bps spread against a 60 bps daily sigma, so a row's open sat an hour and two spread bounces from the previous
close (open leg g_prev 0.36-0.89, inconclusive), where the real vendor files are built from ticks (BTC-USD.CC and
XAUUSD.FOREX read g_prev 0.00-0.19 on the live cache, measured 2026-11-03). Changed, the reader UNCHANGED:

* A1. Prints every 5 minutes; planted spread 4 bps against the 60 bps daily sigma (1 : 15, the upper end of the real
  crosses' spread-to-daily-range ratio: CHFSGD's median daily range 53 bps against a quote-measured 0.55 bps and a
  range-estimated 8-20 bps). The thin session world keeps 150 bps.
* A2. Criterion (iii) as written compared the late world's coherent estimate with the coherent world's estimate over
  DIFFERENT days (the late world holds every Friday with no Saturday row), so sampling noise alone moved it by more than
  25% on one seed. It now reads: on the late world, the shipped CSV readers on coherent bars EQUAL (to 1e-6 relative) the
  same estimator on the coherent world's rows restricted to the same kept days in the same runs; and on raw rows they lie
  more than 25% from that value. Criterion (iv) already proves the kept bars are the planted bars; (iii) now proves the
  WIRING and measures the raw error.
* A3. L2's open_clock clause was a false invariant of the gate's own: `open_clock` MISALIGNED means "open[i+1] is not
  close[i]", which a noisy open causes without a late close (CHFZAR 2004-2008: open_clock MISALIGNED, every quarter's
  range leg COHERENT). Kept in the one direction that holds: an ALIGNED year carries no CLOSE_LATE quarter, and a
  CLOSE_LATE quarter never sits in an ALIGNED year.
* The plant "the open leg read on a session venue" is WITHDRAWN as unfireable on any honest world: on a session venue
  that leg reads the true lag or nothing, so reading it changes no verdict. It is an uncounted trial, named here.

The finding the first run makes, kept: at hourly prints with a spread a third of daily sigma, the reader HOLDS two
thirds of a coherent world's quarters and acts wrongly on none. Its failure mode is to hold, never to move a close.

## Amendment 2, 2026-11-03, after the second run (recorded before the third)

The second run (scratch, not kept) read the late world right in 100% of quarters on every seed, with zero wrong actions
anywhere, and the coherent world COHERENT in only 25-46%: the range leg could not separate. Diagnosis: the planted
daily log-vol AR(1) (phi 0.9, shock sd 0.3, chosen a priori) makes a day's range track the NEXT day's |return| far more
than real data does: simulated median r_next 0.36 against 0.00 / 0.02 / 0.07 / 0.15 on the real coherent continuous
files (XAUUSD 2015-2026, CHFSGD and CHFZAR 2003-2010, BTC-USD 2016-2026), whose r_own medians are 0.78 / 0.69 / 0.67 /
0.84.

* A4, DERIVED FROM DATA by a rule fixed before the search: over phi in {0.9, 0.7, 0.5, 0.3, 0.0} and shock sd in
  {0.3, 0.2, 0.1}, on calibration seeds 101 and 202 (disjoint from the gate's), take the setting whose simulated
  medians (r_own, r_next) are nearest, in Euclidean distance, to the real pooled medians (0.76, 0.05). Result:
  phi 0.7, sd 0.2 (simulated 0.65, 0.08; distance 0.118). The weekend gap stays 0.5 sigma: the real crosses' Monday
  gap before 2011 is 0.55-0.71 of their median daily move (CHFSGD 16.4 / 29.7 bps, CHFZAR 36.8 / 51.7), so the planted
  world keeps the harder of the two real shapes (XAUUSD's is 0.07).
* The run also showed (iii)'s EQUALITY clause failing by up to 0.4 bps on EDGE although (iv) passed: the CSV reader and
  the reference are not computing on the same rows. That is a defect in this gate's reference or in the wiring, and is
  diagnosed before the third run; nothing about the clause is relaxed.
* Diagnosis of (iii), recorded before the third run: the clause's REFERENCE was wrong, not the wiring. The late world
  plants the vendor's measured shape, a row whose range CONTAINS its own (late) close (on the live cache 0 of 4,245
  CHFZAR rows and 0 of 4,262 CHFSGD rows in CLOSE_LATE quarters have a close outside the range). A correct rebuild
  therefore keeps the late row's open, high and low and takes the true close; the coherent world's high and low are
  narrower and are a different bar. A5: the reference is the estimator over the late rows' own open, high and low
  with the planted day's true close, on the same kept days in the same runs, and equality is required as written;
  (iv) now also checks each kept bar's high and low against the late row's. The estimate on the true planted bars is
  printed beside it as the measured cost of the widening (never a pass condition).

## Amendment 3, 2026-11-03, a REDESIGN of the reader after the third run (recorded before the confirmation run)

The third run (scratch, not kept): (ii) zero wrong actions, (iii) exact on every seed after A5, (iv) clean, L2 GREEN,
all five plants RED, and (i) still failing on the coherent world (46-58% COHERENT, the rest MIXED). Diagnosis: every
MIXED quarter had BOTH legs weakened by the weekend. A Monday row's open is the Sunday reopen, a planted gap away from
Friday's close, so the open leg's rms is dominated by those rows (g_prev 0.45-0.75); and Monday's return carries a gap
the range never saw. The real crosses before 2011 show the same shape and read about one quarter in five MIXED.

* A6, the reader changed (by mechanism, not by fitting): the open leg's own premise is that a bar's open is the
  previous bar's close ON A MARKET THAT NEVER SHUT BETWEEN THEM. A row whose previous row in the file is more than one
  calendar day earlier follows a closure (a weekend, a holiday, a missing day), so the open leg no longer reads it. The
  range leg is unchanged. On a seven-day market nothing is skipped.
  Measured before adopting (a Monday-only proxy of the same rule, scratch): the coherent world reads 24 of 24 quarters
  COHERENT on seeds 7 and 11 (was 12 and 14); the late world is unchanged (24 of 24 CLOSE_LATE); the real files move
  only toward fewer MIXED (CHFZAR 7 -> 6, CHFSGD 6 -> 5, XAUUSD and BTC-USD unchanged) and no quarter changes between
  COHERENT and CLOSE_LATE.
* Because the reader changed after seeds 7, 11 and 739923 were seen, the CONFIRMATION run uses fresh fixed seeds 13 and
  17 plus the run day's ordinal plus one, and the record says so. Seeds 7 and 11 are kept in the record as the
  development seeds and are not counted toward the verdict.

## Amendment 4, 2026-11-03, a defect in the reader found by the live census (recorded before the next run)

Running the redesigned reader over all 149 cached ohlcv files read CLOSE_LATE on LTC-USD.CC 2011Q4-2013Q1 (6 quarters)
and on 48 of MXNZAR.FOREX's quarters from 1991Q2. Every one was decided by the open leg alone on rows whose four
columns hold ONE price (`2012-03-01,0.0081,0.0081,0.0081,0.0081`; `1993-03-01,0.001,0.001,0.001,0.001`): there
g_own = 0 by construction, so the leg reads a late close that is not there.

* A7, the reader changed: a row whose high equals its low carries one price, not a bar, and neither leg reads it; a
  quarter with fewer than N_MIN rows that have a range is UNMEASURED. After it the live census reads CLOSE_LATE only on
  CHFSGD.FOREX and CHFZAR.FOREX (from 2010Q4, 63 and 64 quarters) and on MXNZAR.FOREX 2025Q2, the quarter its 1000x unit
  step lands in (fault CL-308; named, not pinned). No planted world holds a single-price row, so L1 cannot move; the
  confirmation seeds of amendment 3 stand. L2 gains a clause: LTC-USD.CC reads no CLOSE_LATE quarter, and MXNZAR.FOREX
  none before 2025. A sixth plant restores the single-price rows and must read RED on that clause.
