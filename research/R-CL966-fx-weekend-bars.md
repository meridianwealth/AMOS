# R-CL966 — weekend-stamped bars in the vendor's FX daily files, and which readers take them as trading days

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-966 (K04,
logged by A2 from CL-962's step 1). No ruling is needed (the row says so). This note is written
as the work goes, so it is on the record before any build.

**Four-step: step 1 of 4**

## 1. Route (R4), so far

**The claim** (CL-966): *"The vendor's FX daily files began carrying WEEKEND-stamped bars in
2025, a change nothing guards ... every reader that joins FX series by date takes them as
trading days."*

1. **Our own data** (measured 2026-11-20, live cache, read only): 156 of the 157 FX daily files
   hold weekend-stamped bars. Counted by stamp year across all of them: 374 (2019), 675, 642,
   700, 726, 934 (2024), then **6,338 (2025) and 8,703 (2026)**. So weekend bars are not new in
   2025; their number rose about tenfold. A Saturday bar of EURUSD carries a value at or within a
   few pips of the Friday bar before it (2025-07-05 1.17702 against Friday 1.17667; 2025-08-23
   1.17152 against 1.17152).
2. **The docstring** of `adaptive_apex/series/series_clock.py` (CL-410) answers what such a bar
   IS: *"the vendor's close is the 00:00 UTC price labelled with the date that midnight
   begins"*, and *"a lag is in CALENDAR days, so an offset bar stamped Saturday is read against
   Friday's UTC day."* So a Saturday-stamped bar is, on the vendor's own clock, the close of
   the week's last trading day, and the clock is a lag, not noise. The same module's checked
   join already handles it: *"A bar moved onto a Saturday or Sunday of a weekday calendar is"*
   dropped for kind 'close' and *"COMPOUNDED into the next kept weekday for kind 'return'"*
   (`align`, `weekdays_only`).
4. **Who consumes.** Readers that join FX daily series through the clock: `capital_framework`'s
   ERC correlations and `seam_repair` (CL-416), `g4_clock`, `t2_live_run`. Readers that join by
   RAW date, with nothing about the weekday: `stats/alignment.aligned_observations` and its
   callers (`research/tail_correlation`, hence `research/held_book` and the judge's pair
   correlations, and `compliance/shortlist`), and `research/basket_lane.align` (measured by
   CL-962: 64 weekend dates in the FX basket's common calendar, all after 2025-08-01).

**Clause (a):** the series clock and the raw-date readers disagree on what a weekend bar is.
The clock calls it Friday's close on a one-day lag; a raw-date reader calls it an extra trading
day. That disagreement is the finding.

## 2. What is not yet measured (the row's OPEN PART), and the next step

For each raw-date reader: how many of the pairs or dates it reads are weekend-stamped FX bars
today, and how far its output moves when they are read through the clock's own rule. Not yet
measured; no build is chosen until it is. Candidates being weighed:

- route each raw-date reader of a weekday instrument through `series_clock.align`;
- one guard in `stats/alignment.aligned_observations` for weekday instruments;
- a declared weekday mix in the daily file's sidecar, so a reader can refuse a file whose
  convention changed.

Each will be broken alone on the stores before one is recommended.
