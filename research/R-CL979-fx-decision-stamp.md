# R-CL979 — the live daily send stamps an FX decision price at a close it is not from

Session A11, worktree wt-A11, 2026-11-29. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-979 (logged by
live-review, batch 6 LF25.14; vault `05-build/open-items.md`). **A four-step ASK, not a build**: the
row is on the live order path, so nothing is built in `scripts/t2_live_run.py` (ledger, F14 note:
*"CL-979 ... is on the live order path and goes to Hussain as a four-step ask; nothing is built in
`scripts/t2_live_run.py`"*).

**Four-step: step 1 of 4**

## 1. Route (R4)

**The claim** (the row): *"T2 records an FX decision price under the 17:00 New York close of date D
(`series_clock.anchor_close_utc`), but the value it reads is the vendor's row dated D, which is the
00:00 UTC price of D, about 22 hours earlier."*

- Step 2, the failing thing's own docstring: `scripts/t2_live_run.py` `_decision_bar`: *"(day,
  close, close_epoch) of the newest cached daily bar on or before `on` that had CLOSED by
  `at_epoch` ... its close comes from `series_clock.anchor_close_utc`, the series' ruled close."*
  The code reads the cache row by `d[:10] <= day`, then
  `close = anchor_close_utc(instrument, _d.date.fromisoformat(d)).timestamp()`.
- Step 3, the provenance and its scope: `series/series_clock.py`'s own header: *"the vendor's close
  is the 00:00 UTC price labelled with the date that midnight begins (ledger addendum 818 measured
  the same close time from the vendor's minutes)"*. `anchor_close_utc` for `.FOREX` returns
  `fx_day.day_end_utc(day)`: *"The instant trading day `day` closes: 17:00 New York on `day`."*
  Each owner's docstring is right about its own value. The contradiction is in joining them:
  clause (a), the finding.
- Step 4, who consumes it: the intent journal's `bar_close`, `decision_bar` and `decision_price`
  (`journal.append("SUBMIT_INTENT", ... bar_close=bar_close, decision_bar=bar_day,
  decision_price=bar_px ...)`); `_order_identity` puts `bar_close` into the order tag;
  `runtime/execution_delay.py` (`bar_close_s`, *"the bar the decision acted on"*) measures the
  delay from it; `research/implementation_shortfall.py` prices the Perold shortfall from
  `decision_price`.
- Step 5, what happened, measured below.

## 2. Step 1 — route, and each option broken alone on our stores

### Measured on our stores (2026-11-29, live tree, read only)

`research/measure_cl979_fx_stamp.py` over the live cache's 1h and daily files, the last 260 days:

| Pair | Daily row D vs the 1h close at 00:00 UTC of D (median) | Price at 17:00 NY of D vs at 00:00 UTC of D: median / p90 / max | Days |
|---|---|---|---|
| CHFZAR | 0.036% | 0.33% / 0.87% / 2.24% | 181 |
| CHFSGD | 0.013% | 0.22% / 0.47% / 1.28% | 185 |
| MXNZAR | 0.032% | 0.33% / 0.86% / 1.89% | 181 |

So the row is right. The daily row dated D IS the 00:00 UTC price of D, to a few hundredths of a
percent. The price at the close T2 stamps it with is a median 0.2-0.3% and up to 2.2% away. The
stamp is about 21-22 hours late (17:00 New York is 21:00 or 22:00 UTC by DST). Example from the
cache: CHFZAR's row dated 2026-11-28 (a Saturday) reads 20.7775, and the 1h bar stamped
2026-11-27 22:00 (closing at 23:00 UTC) reads 20.7773.

**Exposure today.** `data/tester/t2_status.json` (as of 2026-11-29) lists four FX strategies on
T2's status: S-BG-7669 (CHFSGD), S-BG-7685 (CHFZAR), S-BG-7900 and S-BG-7903 (MXNZAR). Every
family's live count is `live_n: 0`, and `live_rows_without_shortfall` is 0. No live FX decision
has been recorded yet, so no record is wrong today. Every FX decision T2 sends from now on would
be.

**What the stamp does besides label the price.** `_decision_bar` admits a row only once its
stamped close has passed the send time (`close <= float(at_epoch)`). Under the 17:00 NY stamp, a
send between 00:00 UTC and 17:00 NY of D decides on row D-1 although row D exists (the row's own
evidence: CHFZAR's and CHFSGD's row dated 2026-11-20 was written at 00:53Z that day). The stamp
also enters the order tag (`_order_identity(strategy_id, bar_close, ...)`).

### The options, each broken alone

- **(o0) Leave it, a stated limit.** Breaks: every FX T2 decision's `bar_close` is about 21-22
  hours later than the price's own time. The delay `execution_delay` measures from it is short by
  that much. The decision price is labelled as the FX day's close although it is a median 0.2-0.3%
  away from it. Zero records today, all of them from the first live FX send.
- **(o1) Re-stamp at the value's own time** (`bar_close` = 00:00 UTC of D for a `.FOREX` daily
  row). Breaks: (i) the price is unchanged, so the Perold shortfall value is unchanged; only its
  time attribution becomes true. (ii) The closed-by-send check now admits row D from 00:00 UTC of
  D, so a send in the day decides on row D. Whether the signal T2 acts on read row D at that hour
  is a question of what `consumable` (CL-482) holds back for FX. If it held row D back, the
  decision bar would name a bar the signal did not read (to be measured in step 2). (iii)
  `series_clock` says the clock CHANGES over history (*"lag 0 every year to 2010 and lag -1 every
  year from 2011"*). A fixed 00:00 UTC stamp is right only for the period the reading covers, so
  the stamp must come from the clock reading per period, not a constant.
- **(o2) Re-label: row D is FX day D-1's close**, stamped `anchor_close_utc(D-1)`. Breaks: (i) a
  residual of about 2-3 hours (the value is at 00:00 UTC, FX day D-1 closed at 21:00-22:00 UTC).
  (ii) The recorded decision day becomes D-1 while every series, signal and the decision id
  (`t2:{strategy_id}:{as_of}`) key it as D: two dates for one row.
- **(o3) Read the true 17:00 NY price** from the 1h cache (the bar ending at `fx_day.day_end_utc(D)`)
  or the FX candle store (`series/fx_candle`, CL-967, ends 2026-10-16 and has no schedule). Breaks:
  (i) the decision price then differs from the value the signal read, by the 0.2-0.3% median
  above. Perold's decision price is the price at the decision, and the decision was made on the
  daily row. (ii) It adds a second source to the live path: the 1h file is current (CHFZAR ends
  2026-11-27 22:00) but has its own refresh, and the candle store is stale. (iii) It changes the
  recorded shortfall by the same 0.2-0.3% median.

**Left for step 2:** what `consumable` holds back for an FX daily row on the live path (decides
(o1)(ii)); what the Perold and delay literature define the decision price and decision time to be;
and whether the per-period clock reading (`series_clock.reading_for`) can be asked on the live
path at send time.

## 3. Step 1, continued — the clock is per SYMBOL, and two refinements of (o1) broken alone (2026-11-29)

**Measured, which hour a daily row dated D is.** `research/measure_cl979_fx_stamp.py --scan`
(live cache, read only, last 260 days per pair). For each pair, the median |row D / the 1h close
at 00:00 UTC of D + h| over h from -26 to +25 hours, best h kept:

| Pair | Best h (hours from 00:00 UTC of D) | Median gap |
|---|---|---|
| CHFZAR | 0 | 0.035% |
| CHFSGD | 0 | 0.013% |
| MXNZAR | 0 | 0.032% |
| EURUSD | +21 | 0.027% |
| GBPUSD | +21 | 0.011% |
| USDJPY | +21 | 0.016% |
| AUDUSD | +21 | 0.033% |

Across all 152 pairs with both a 1h and a daily file:

| Best h | Pairs | Examples |
|---|---|---|
| 00:00 UTC of D (h −1 to +1), gap ≤ 0.1% | 35 | AUDMXN, AUDZAR, CADZAR, CHFNOK |
| about 17:00 NY of D (h +20 to +23), gap ≤ 0.1% | 66 | AUDUSD, AUDJPY, CADCHF |
| about 17:00 NY of D, weak (gap > 0.1%) | 8 | the JPY crosses |
| another hour or no clean match | 32 | MXN and SEK crosses, self-pairs like EUREUR |
| too few rows to read | 11 | |

So the vendor's daily row is the 17:00 New York close for the majors and most liquid crosses. For
the crosses it builds (CHFZAR, CHFSGD, MXNZAR, all three on the live T2 list), it is the price at
00:00 UTC of D. **The row's claim is right for the live T2 FX strategies and wrong as a general
statement**: on 66 pairs the 17:00 NY stamp is correct. This is CL-410's finding again: the clock
belongs to the symbol and the period, not to the asset class (`series_clock` header: *"One lag per
symbol, which the row's measurement reads, is wrong for every year it does not cover"*).

**A third clock on the same row.** The completeness calendar (`runtime/session_calendar.py`, venue
`fx`) closes an FX daily bar at 00:00 UTC of D+1: *"the latest candidate is the one that never
trusts an open bar. Provisional R-F14-1."* So the forward stage admits row D a day after the price
is final for the crosses, and about 2-3 hours after it for the majors. That is a declared,
deliberately late choice, not this row's defect, and it bounds every option below: T2's
closed-by-send check must not admit a row the forward stage would still withhold.

**(o1) splits in two. Each is broken alone:**
- **(o1c) Re-stamp every `.FOREX` row at 00:00 UTC of D, a constant.** Broken by the table: on the
  66 + 8 pairs whose row is the 17:00 NY close, it would stamp the price 21-22 hours EARLY. That is
  the same error in the other direction, on more pairs than it fixes.
- **(o1r) Re-stamp at the symbol's measured clock** (`series_clock.reading_for(symbol)`, the
  per-quarter reading CL-410 built), and keep the ADMISSION time at the completeness calendar's
  close. Breaks: (i) where the reading is UNMEASURED or the pair reads no clean hour (43 of 152),
  no stamp is known, so the record must say UNMEASURED rather than guess (clause (c)). (ii)
  `reading_for` computes correlations over the cache when asked. Whether that is affordable at
  send time on the live path, or must be read from a stored reading, is not yet measured. (iii)
  Two stamps per decision (the price's own time, and the time the row was admitted) change the
  journal's row shape, which `execution_delay` and the shortfall reader would have to read.

(o2) and (o3) are unchanged by this. (o2)'s re-label is wrong on 74 pairs for the same reason as
(o1c). (o3) is not affected by the clock, since it reads a 1h bar by its own stamp.

## 4. Step 2 — the sources, graded, read at each of step 1's breaks (2026-11-29, session A11)

### Graded sources

| Grade | # | Source (for a B, what its publisher sells) | Depth | What it says | Bears on |
|---|---|---|---|---|---|
| C | 1 | Cesari, R. and Marzo, M., "Effective Trade Execution", arXiv 1206.5324 (an unrefereed academic survey; graded C as an unrefereed preprint, as R-CL963 graded one). Read in full (28 pages, text extracted locally) | full text | *"The decision price is the price at which the choice to invest has been actually made."*; *"The problem with such information is that the decision/arrival price is not always recorded by the investor."*; Perold's paper portfolio *"depends on three factors: (1) the price where the decision to invest was made, Pd"* | the decision price is the price the decision was made ON, not a nominal close: against (o3); for keeping the value the signal read and recording when it was from (o1r) |
| B | 2 | Mittal, H. (ITG), "Implementation Shortfall – One Objective, Many Algorithms", cis.upenn.edu/~mkearns/finread/impshort.pdf (ITG sells execution algorithms and TCA). Read in full (13 pages, extracted locally) | full text | *"Perold (1988) defines implementation shortfall as the difference in return between a theoretical portfolio and the implemented portfolio. When deciding to buy or sell stocks during portfolio construction, a portfolio manager looks at the prevailing prices (decision prices)."* | the same: the decision price is what prevailed when the decision was taken. The instant matters as much as the value |
| C | 3 | **Contrary.** Thomson Reuters sponsored content, Euromoney, 2016-09-21, "Eyes on the price: what's next for FX transaction cost analysis" (marketing; Thomson Reuters sells the WM/Reuters fix and TCA). Page read via the research leg's fetch | full page; quotes as the fetch extractor returned them | *"corporates and banks use a variety of simpler benchmarks, including the price at a specific time of day"*; *"Institutions are nowhere near a consensus view on what is the best benchmark for FX, however."* | a fixed-time benchmark (a 17:00 NY close, in our case) is common practice in FX. For (o3), as a benchmark, not as the decision price. Never leaned on |
| B | 4 | FXCM, rollover help page, fxcm.com/markets/help/rollover-are-trades-held-over-the-weekend-affected-by-trade-rollover/ (FXCM sells retail FX trading) | full page; extractor quote | *"the rollover available on the Trading Station II is for the upcoming 5pm ET (New York Time) debit/credit."* | the 17:00 New York roll as one broker's practice. The FX day itself is already ruled (addendum 768), so this is not re-opened |

**NOT USED:** Perold 1988 itself (ProQuest refused; not read). CFA Institute, "Trade Strategy and
Execution" (2026 refresher; summary page only, the reading is behind the Learning Ecosystem). Its
contrary line, that index funds benchmark to the close *"because these prices are used for fund
and benchmark valuation"*, is abstract depth, so not used. The FCA's "Fixing the Fix?" (summary
only). Kissell 2006 (cited by MathWorks, not read). The EBS value-date calendar (timed out).
Wikipedia (C, not leaned on).

### Our own measurements at the breaks (2026-11-29, live tree, read only)

- **(o1r)(ii), send-time cost:** `series_clock.reading_for` took 0.25 s (CHFZAR.FOREX) and 0.39 s
  (EURUSD.FOREX) against the live cache, memoised on the files' (path, size, mtime). Its readings
  agree with the hour scan: CHFZAR 2026Q3 `OFFSET`, lag −1 (row D is the 00:00 UTC price of D);
  EURUSD every 2026 quarter `ALIGNED`, lag 0 (row D is D's own close). CHFZAR 2026Q2 reads `MIXED`
  (*"lag -1 carries r 0.76 < 0.8 of the bar's variance"*), which (o1r) would record as UNMEASURED.
  Affordable on the live path. The reading resolves the DAY, not the hour: an ALIGNED row's hour
  (the scan says about +21 h, the 17:00 NY close) comes from the ruled FX day, not from the
  reading.
- **(o1r)(i), how often no stamp is known:** 43 of 152 pairs read no clean hour in the scan. Of the
  live T2 FX pairs, CHFZAR and CHFSGD read OFFSET in their latest quarter, and MXNZAR is not yet
  read by `reading_for` in this note.
- **Caveat on the scan:** its hours are fixed UTC offsets over the last 260 days, mostly New York
  daylight time, when 17:00 NY is 21:00 UTC. In standard time the same close is 22:00 UTC. The
  +21 h best fit is the 17:00 NY close within that hour.

### What the sources do to step 1's breaks

- **(o0) leave it:** sources 1 and 2 say the decision price is what prevailed when the decision was
  taken. Recording it 21-22 hours after it prevailed, on the crosses, breaks the measure's own
  definition. The break stands.
- **(o1c) a constant 00:00 UTC stamp:** stays broken by our own scan (74 pairs would be stamped
  early). No source rescues it.
- **(o1r) the symbol's measured clock:** consistent with sources 1 and 2 (the value the decision
  used, at the instant it was from), and affordable (0.25-0.39 s). Its remaining breaks are
  UNMEASURED periods (record UNMEASURED, never a guess) and the journal's row shape.
- **(o2) re-label to D-1:** no source bears on it. It stays broken on 74 pairs.
- **(o3) the true 17:00 NY price:** source 3 (C) is the only case for a fixed-time benchmark, and it
  concerns benchmarking, not the decision price. Sources 1 and 2 make the decision price the value
  the decision used. (o3) would make it a price the signal never saw. Broken as a DECISION price.
  Kept as a candidate second benchmark only if Hussain wants one.

## 5. Step 3 — the recommendation, from steps 1 and 2, before any pre-registration (2026-11-29, session A11)

**Recommendation: (o1r).** For a `.FOREX` daily row, T2 records the decision price it read (unchanged)
with the time that price is FROM, read from the symbol's own measured clock:
- `series_clock.reading_for(symbol)`, the period covering the row's date: `OFFSET` with lag −1 →
  the price is from 00:00 UTC of D; `ALIGNED` with lag 0 → from 17:00 New York of D (the ruled FX
  day, `fx_day.day_end_utc`).
- `MIXED`, `UNMEASURED` or any other verdict → the record says UNMEASURED, and the delay reader
  counts the order as decision-to-fill only. That is what it already does where no bar is cached
  (`_decision_bar`'s *"the delay reader counts the order as decision-to-fill only"*).
- The ADMISSION rule does not change: a row is still taken only once the completeness calendar
  closes it (provisional R-F14-1).

**Why, from the steps:**
1. Sources 1 and 2 define the decision price as the price at which the decision was actually made.
   (o1r) keeps that price and records its true instant. (o3) would put a price the signal never saw
   in its place (step 2).
2. The clock is per symbol: 35 pairs at 00:00 UTC, 74 at the 17:00 NY close, 43 unclear (step 1
   continued). Any constant, whether (o0), (o1c) or (o2), is wrong on one class, and (o1r) is the
   only option that is not.
3. The reading exists, is cheap (0.25-0.39 s, memoised) and agrees with the hour scan (step 2).
4. Where the clock is not known it says so (clause (c)), rather than stamping a guess.

**What it does NOT do:** it does not move the admission time, which is the forward stage's
completeness rule. It does not change any signal or any price. It does not touch the FX day, ruled
in addendum 768. It does not decide whether a 17:00 NY benchmark should ALSO be recorded beside
the decision price (o3 as a second benchmark). That stays open for Hussain, with no recommendation.

**What goes to Hussain (R-CL979-1, once step 4 reads):** (o1r) on the live path, `scripts/t2_live_run.py`
`_decision_bar`, with the journal row gaining the price's own time and the clock verdict it came
from. On a yes, engineering: the change in `_decision_bar`, `execution_delay` reading the new field,
and a test planting an OFFSET pair and an ALIGNED pair.

### The criteria step 4 will apply, fixed now (pooling fixed: PER CELL; a cell is one world kind × seed)

Worlds are planted FX pairs: an hourly price path, and a daily row built from it on a planted
clock. The gate reads each world's clock with the real `series_clock.read_clock`, its anchor being
`intraday_anchor` over the planted hourly bars, so reading errors are in the test, not assumed
away. Kinds: OFFSET (row D = the price at 00:00 UTC of D); ALIGNED (row D = the price at 17:00 New
York of D); SWITCH (OFFSET for the first half of history, ALIGNED after, CL-410's history shape);
MIXED (each day's row drawn from either clock with probability one half). The "error" of a stamp
is |the recorded time − the planted time of the price|.

- **F1 (accuracy).** In OFFSET, ALIGNED and SWITCH cells (SWITCH without the quarter that holds the
  switch), (o1r)'s stamped days have mean error ≤ 1 hour, and at most 1% of stamped days carry an
  error over 1 hour.
- **F2 (honesty).** In MIXED cells, at most 5% of days carry a STATED stamp with an error over 1
  hour. The rest are correct or UNMEASURED.
- **F3 (coverage).** In OFFSET and ALIGNED cells, (o1r) states a stamp on at least 90% of days, so
  it is not passing by saying UNMEASURED everywhere.
- **F4 (admission).** On every day of every cell, (o1r) admits no row earlier than the completeness
  calendar's close: zero violations.

**Plants (must FAIL their criterion):** (o0), the 17:00 NY stamp everywhere, fails F1 in OFFSET
cells. (o1c), 00:00 UTC everywhere, fails F1 in ALIGNED cells. **Twin (must PASS):** in ALIGNED
cells (o0) passes F1, since the current stamp is right on that class. **Decision rule:** (o1r) is
recommended as stated if F1-F4 hold in every cell on every seed and the plants and twin behave as
stated. If F2 fails, (o1r) goes with its misreading rate stated and no recommendation. If F1 or
F3 fails, it is withdrawn. A plant or twin that does not behave as stated is reported as a defect
of the gate.

**Provenance (R1), all CHOSEN A PRIORI:** 1 hour is the anchor's own resolution (the 1h bar), so a
stamp cannot be judged finer. 1% wrong stamps is about one wrong decision record in a hundred.
5% for MIXED is looser, because a mixed clock is the case the reading exists to refuse. 90%
coverage keeps (o1r) from passing F1 by refusing to stamp. F4's zero is a rule, not a rate.

## 6. Step 4 — pre-registration, committed before the gate exists (2026-11-29, session A11)

**Gate to come, committed ALONE after this section and before any scored run:**
`scripts/mc_cl979_fx_stamp.py`. Pure simulation, stdout only, writes nothing.

**Worlds** (every figure CHOSEN A PRIORI, R1):
- Hourly prices from 2023-01-02 to 2025-12-31 (twelve quarters, enough for `read_clock`'s
  per-quarter verdicts). Hourly log returns are iid normal with volatility 0.10 a year scaled to an
  hour (sqrt(8,760)), about a major's; no drift.
- The market is shut from Friday 17:00 New York to Sunday 17:00 New York (`fx_day`): no bars, and
  the price is unchanged across the gap.
- Hourly rows are keyed by the bar's OPEN in UTC ("YYYY-MM-DD HH:MM"), each valued at the bar's
  close, the vendor's convention.
- Daily rows, weekdays only: **OFFSET** row D is the price at 00:00 UTC of D; **ALIGNED** row D is
  the price at `fx_day.day_end_utc(D)`; **SWITCH** is OFFSET before 2024-08-15 and ALIGNED from
  then (F1 leaves out 2024Q3, which holds the switch); **MIXED** draws each day's row from either
  clock with probability one half.
- Symbol `XXXYYY.FOREX`, so `anchor_close_utc` and the completeness calendar treat it as FX.

**Reading:** the real `series_clock.read_clock(symbol, daily_rows, [("intraday",
intraday_anchor(hourly_rows, symbol))])`, one verdict per quarter.

**Policies:**
- **(o1r):** stamp row D at 00:00 UTC of D where D's quarter reads `OFFSET` with lag −1, at
  `fx_day.day_end_utc(D)` where it reads `ALIGNED` with lag 0, and UNMEASURED otherwise.
- **(o0) plant:** `fx_day.day_end_utc(D)` always.
- **(o1c) plant:** 00:00 UTC of D always.
- Admission for every policy: `session_calendar` venue `fx` `bar_close_utc(D)`.

**Cells:** kind (OFFSET, ALIGNED, SWITCH, MIXED) × seed. **Seeds:** 979, 20261129, and fresh 11
(declared now). **50 worlds per cell** (the reading costs about a quarter of a second a world).

**Criteria, exactly as section 5 fixed them, per cell:** F1 (OFFSET, ALIGNED, SWITCH without
2024Q3): over (o1r)'s stamped days, mean error ≤ 1 h and the share with error > 1 h ≤ 0.01. F2
(MIXED): the share of all days with a stated stamp in error by > 1 h ≤ 0.05. F3 (OFFSET, ALIGNED):
the share of days stamped ≥ 0.90. F4 (every cell): zero admissions earlier than the calendar
close. Plants: (o0) fails F1 in OFFSET, (o1c) fails F1 in ALIGNED. Twin: (o0) passes F1 in
ALIGNED. Decision rule as section 5.

**Predictions stated before any run:**
1. **F4 holds by construction.** Every policy admits at the calendar close; the check only proves
   the gate does not read a row early.
2. **MIXED quarters should read `MIXED` or `UNMEASURED`**, since a half-and-half clock splits the
   correlation across lags 0 and −1. If `read_clock` instead calls some of them `OFFSET` or
   `ALIGNED`, F2 is where it shows.
3. **SWITCH's 2024Q3** is left out of F1 by the pre-registration. It is reported, not scored.

## 7. Step 4 — results (2026-11-29, session A11)

The gate `scripts/mc_cl979_fx_stamp.py` (committed alone at 07481d4d) was run as committed against
its pre-registration (1bad49ef), on the fixed seeds 979 and 20261129 and fresh seed 11, at 50 worlds
per cell: `py -3.14 scripts/mc_cl979_fx_stamp.py --seed 11 --worlds 50`.

| Cell | (o1r) mean error | (o1r) wrong stamps | (o1r) coverage | (o0) mean error | (o1c) mean error |
|---|---|---|---|---|---|
| OFFSET (3 seeds) | 0.0 h | 0.000 | 0.968-0.973 | **21.35 h**, all wrong | 0.0 h |
| ALIGNED (3 seeds) | 0.0 h | 0.000 | 1.000 | 0.0 h (twin passes) | **21.35 h**, all wrong |
| SWITCH, without 2024Q3 (3 seeds) | 0.0 h | 0.000 | 0.969-0.996 | 11.62 h | 9.76 h |
| MIXED (3 seeds) | wrong STATED stamps: 0.014-0.020 of all days | | 0.033-0.048 | 10.69-10.77 h | 10.58-10.66 h |

- **F1-F4 all hold for (o1r) in every cell on every seed.** F4 holds by construction (prediction 1).
  The unscored count beside it (days the calendar admits a row before its price exists) is 0
  everywhere.
- **Plants and twin as stated.** (o0) is wrong on every OFFSET day by 21.35 h, and (o1c) on every
  ALIGNED day by the same. (o0) is right on ALIGNED.

**What the reading did** (quarter verdicts over each cell's 600 quarters):
- OFFSET read `OFFSET` −1 in 581-584 and `MIXED` in 16-19, which is where coverage falls short of
  1.
- ALIGNED read `ALIGNED` 0 in all 600.
- MIXED read `MIXED` in 491-506 and `UNRELATED` in 74-83 (prediction 2), but **`ALIGNED` in
  19-29**. On those quarters (o1r) states a stamp that is wrong on about 42-44% of its days.
  That is the misreading rate the decision rule asked to see: within F2's 5% (1.4-2.0% of all
  days), and stated here.

**Reading against the pre-registered rule:** F1-F4 hold in every cell on every seed, and the plants
and twin behave as stated. **(o1r) is recommended as stated.**

**Limits.** The worlds are iid hourly returns with no volatility clustering and no holidays. The
gate tests the reading's verdict-to-stamp mapping, not `reading_for`'s choice of daily file
(`adjusted_source.resolve`), which the live path also goes through. MXNZAR's live reading was not
taken in this note. On the live cache CHFZAR 2026Q2 reads `MIXED`, so a live CHFZAR decision dated
in such a quarter would be recorded UNMEASURED.

**Simulation leg:** scripts/mc_cl979_fx_stamp.py

**Agreement:** the code (T2 stamps every FX row at the 17:00 NY close), the vault (the row: *"the
00:00 UTC price of D"*) and the research (the decision price is the price at which the decision was
actually made) agree that the recorded time must be the price's own. They DISAGREE on what that
time is. The row says 00:00 UTC, which is true of the 35 crosses including the live T2 ones. The
code says 17:00 NY, which is true of the 74 majors. Our scan and the clock reading settle it per
symbol, which is what (o1r) does.

**The ask, R-CL979-1 (to amos-assistant):** (o1r) as section 5 states it, on the live path; and
separately, whether a 17:00 NY benchmark should be recorded BESIDE the decision price (o3 as a
second benchmark), with no recommendation.

## 8. Provisional build of (o1r) (2026-12-02, session A9, worktree wt-A9)

Dispatched in batch B-2026-12-02b (Hussain, 2026-12-02: "all 14 with the four research ones built
provisionally"). The row is tagged LIVE PATH, so the wiring is HELD behind a flag. The decision is his.

- **Built.** `series_clock.price_from_utc(symbol, day, reading=None)`: for `.FOREX`, the period
  covering `day` gives OFFSET lag -1 -> 00:00 UTC of D, and ALIGNED lag 0 -> the ruled close (17:00 NY).
  Any other verdict or lag, or no covering period, gives (None, verdict / UNMEASURED). Other suffixes
  give their ruled close, unchanged. `t2_live_run.DECISION_PRICE_TIME` is held False, and
  `_decision_price_time` adds `price_from` and `price_clock` to the SUBMIT_INTENT. `bar_close`
  (admission, order identity) is unchanged. `execution_delay._bar_start` measures from `price_from`
  where the intent carries it, and None (unmeasured) counts decision-to-fill only, as a missing bar
  already does.
- **What the mechanism does that the check does not require (R3).** The row asks only for a correct
  stamp. The build also reads the clock per period, so a pair whose clock changed (CHFZAR lag 0 to
  2010, -1 from 2011) is stamped per date. A clock that cannot be read is recorded with its reason
  rather than dropped. The delay reader is moved onto the same field, so the shortfall and the delay
  stand on one instant.
- **Measured on our stores** (live cache, read-only, 2026-12-02). CHFZAR and CHFSGD read OFFSET at
  2026-11-20 and 2026-09-15, so their price is from 00:00 UTC (22 h and 21 h before the 17:00 NY stamp).
  EURUSD and GBPUSD read ALIGNED, at 22:00 and 21:00 UTC. This agrees with section 3.
- **Tests.** `tests/test_cl979_price_from.py`. On HEAD: 14 collected, 13 failed, 1 passed (the
  absent-field twin). Build: 14 passed. Neighbours `test_f132_t2_reads_and_journal.py` and
  `test_cl536_t2_unknown_order.py` are green (79 passed with the new file).
- **Break-test (seven items).** No figure is fitted, no label is read in hindsight, and the per-cell
  bars are section 7's. One option. No cost figure moves (the registry is untouched). Addendum 768's
  FX day is re-used, not re-ruled. `reading_for` is re-used, and no second clock reader is added.
- **Held, and still open for Hussain.** Flipping `DECISION_PRICE_TIME`, and the second question
  (record a 17:00 NY benchmark beside the decision price), which has no recommendation.

**Agreement:** the code (the clock reading per symbol), the vault row (stamp 22 h late) and the
sources (decision price = the price the decision was made at) agree. The disagreement is the row's
generality: majors are ALIGNED, so a constant re-stamp would be wrong on them. The per-symbol reading
is the reconciliation.

## 9. RULED and turned on (2026-12-03, session A9, worktree wt-A9)

Hussain ratified R-CL979-1 as recommended in ledger addendum 1542 item 18: *"(o1r) as built;
t2_live_run.DECISION_PRICE_TIME turns on. It reaches the live path only through an adopted release. The
second question (a 17:00 NY benchmark beside the decision price) had no recommendation and is NOT ruled."*

- **On.** `t2_live_run.DECISION_PRICE_TIME = True`, with its ruling cited on the constant.
- **Tests.** The held test is retired by function identity and replaced by
  `test_the_ruled_decision_price_time_is_on`, which is RED at HEAD, plus `test_twin_the_flag_off_adds_nothing`,
  the revert path.
- **Still open, NOT ruled:** the 17:00 NY benchmark question. It stays open, tagged RULING CL-979.
