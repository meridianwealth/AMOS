# CL-1113: the paper step loop steps FX bars dated on a weekend

Cluster F14-VENDOR-FETCH-AND-TIME, hand #16, engineering row (no ruling). Session A10, worktree wt-A10,
2026-12-11.

## Route (R4, with file and quote)

The claim (vault `05-build/open-items.md`, CL-1113): *"The paper step loop steps FX bars dated Saturday; the
venue calendar exists and is not consulted."*
- **Step 1, our own data.** Live `data/cache/MXNZAR_FOREX_daily.csv`, `CHFSGD_FOREX_daily.csv` and
  `CHFZAR_FOREX_daily.csv` carry 119, 376 and 377 weekend-dated bars. Since 2026-09-01 they carry 18, 16
  and 17. Their moves against the bar before are not repeats: median |move| 0.24% to 0.45%, and only 2, 10
  and 7 equal the previous close.
- **Step 2, the docstring.** `adaptive_apex/testing/t1_paper.py` `step_paper` steps every date it is given:
  `for i, d in enumerate(dates)` ... `px = closes[d]`. Its own comment on carried decisions defers calendar
  questions to *"the venue's own calendar ... the data-quality chain"*, which owns only the LAST bar's
  freshness.
- **Step 4, who consumes.** T1 and T0 both take the series through `adaptive_apex/testing/forward_series.py`
  `consumable` (`scripts/t1_paper_run.py` line 379; `scripts/t0_parity_run.py`). Nothing between the cache
  and the step consults `runtime/session_calendar.py`.
- **Step 6, the ledger.** CL-966's fix (`stats/alignment.fold_weekday_returns`, `series_clock.align`) covers
  return JOINS only. `series_clock`'s own docstring rules that a CLOSE on a weekday calendar's weekend is
  *"DROPPED for kind 'close' (a close-to-close return across the gap still carries it)"*.

## Differential

- **K1, the step consumes every vendor date, and weekend dates are among them.** This predicts that the
  forward series handed to `step_paper` contains weekend dates. Confirmed on HEAD: the plant
  `test_plant_a_weekend_fx_bar_is_not_consumable` reads 12 weekend dates kept out of 40 days.
- **K2, the weekend bars are vendor repeats of Friday, so stepping them is harmless.** This predicts equal
  closes. Refuted: most weekend bars move (step 1), so each one is a booked return and a possible decision on
  a day the venue was shut.

## Gap

What is missing: the forward stage does not ask the venue's calendar which daily bars are trading days.
What the system does today: every vendor-dated bar is stepped. A weekend FX quote is marked as a close, a
decision can be taken on it, and the fill lands on the next vendor bar, which may itself be a weekend bar.

## Classification

Testing / paper evidence. No money, no venue order, no universe, no compliance, no §51 or §46.3
amendment, no append-only rewrite, no external send. No new number: the rule is `series_clock`'s ruled
drop for a close, and the calendar is the registered `session_calendar` one (FX: Monday to Friday, the New
York 17:00 roll, addendum 768). Not parked.

## Pre-mortem

Assume this failed within a month. The likely causes:
1. A calendar holiday rule is wrong and drops a real trading bar. This is bounded: FX has no holidays
   (`_no_days`); the equity calendars' holiday rules are the ones `bar_completeness` already trusts, and each
   drop is named on the record (`off_session_dropped`, `off_session_last`).
2. A leg whose state's `last_date` is a weekend bar resumes. That bar is no longer in the series, so a
   carried pending decision expires by `step_paper`'s own G14 rule (*"`last` is absent from the series"*).
   That is one expiry, of a decision taken on a shut day. It is recorded as expired and never filled.
3. A rule's signal moves because the weekend bars no longer feed its indicators. The forward stage now
   computes on trading days, and the creation backtest's own series still carries them. This is a stated
   limit, below.
4. A symbol with no registered venue (`.SW`, `.AS`, `.PA`) keeps weekend bars. `venue_for` refuses to guess
   a venue, and so does this (twin `test_twin_an_unregistered_venue_is_untouched`).

## Own measurement (derived from data, live tree, read-only, 2026-12-11)

The three FX caches' weekend bars are counted in the Route section. The audit's count (row, V-112): 10
Saturday-dated leg-bars on the four FX legs in `data/tester/t1_state.jsonl`, 2 of which moved equity.

## Graded sources (added 2026-12-14 before the note's first commit; carried from `research/R-CL966-fx-weekend-bars.md`, which fetched and graded them, rows 1 to 4, and is not re-fetched here)

| Grade | Source (what it sells) | Quote | What it bears on here |
|---|---|---|---|
| B | Cboe FX, trading hours, cboe.com/about/hours/fx (Cboe sells FX spot trading) | *"Sunday 5:00 p.m. ET"* to *"Friday 5:00 p.m. ET"* | spot FX has no session on a Saturday UTC day, so a Saturday-dated close is not a session close and the step should not book it |
| B | EODHD, end-of-day API (EODHD sells the data) | *"Crypto and forex pairs trade around the clock, so their last bar is the current UTC day"* | the vendor stamps FX by UTC calendar day, which is how weekend-dated rows enter the cache |
| B | EODHD's own FAQ, forex working hours (same vendor) | *"Forex operates 24 hours a day, five days a week."* | the vendor's own words contradict its weekend rows: clause (a), two owners at one vendor disagree |
| C | **Contrary.** IG, weekend trading (IG sells weekend CFDs) | *"Weekend prices for indices, forex and gold are quoted separately to their weekday counterparts."* | weekend FX quotes exist, but as a separate retail CFD market and not interbank spot; never leaned on, it shapes only the stated limit that a weekend print is not the leg's market |

Decided on the B rows plus our own measurement (no A source exists for a vendor's stamping convention); the C row is read and not leaned on.

## Reconciliation

The code stepped every vendor date. The vault's CL-966 ruled the weekend rule for joins, and `series_clock`
already carries the close rule. The research behind CL-966 (`research/R-CL966-fx-weekend-bars.md`) measured
the vendor's weekend stamping. They disagree only in scope: the rule existed and was not applied at the
forward stage. This build applies it there, through `off_session` in `forward_series`, so T0 and T1 cannot
disagree.

**Stated limit.** The creation backtest (`research/` readers) still computes signals over a series that
includes weekend bars. A forward signal on an FX leg can therefore differ from the backtest's on the same
day. The judge's series and the paper series now differ by exactly the dropped dates, and the record names
them.

**Simulation leg (planted run):** tests/test_cl1113_weekend_bar_step.py

No figure, threshold or policy number moves, so there is no Monte Carlo. The planted run is 3 plants, red on
HEAD 5b5472bd (12 weekend dates kept, no record field, weekend bars booked), and 3 twins (crypto keeps its
weekends; a weekday equity series is unchanged; an unregistered venue is untouched).

**Agreement:** the code reading, the store measurement and the planted run agree that weekend FX bars
reach the paper step and move equity. They disagree with the creation side, which still reads them. That
is recorded as the limit above, not resolved here.
