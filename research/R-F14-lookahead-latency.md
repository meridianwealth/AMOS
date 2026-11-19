# R-F14 lookahead and latency — the eight candidate rules, a four-step investigation

Session A11, worktree wt-A11, 2026-11-19. Cluster F14-VENDOR-FETCH-AND-TIME (rows CL-787, CL-811,
CL-856, CL-858). Sent out by Hussain's word in ledger note fe8a297e: *"the lookahead-and-latency
design research ... as a four-step investigation; no rule of it is ruled by this note."*

Four-step status: all four steps landed (1, 2, 1b, 3, 4a, 4b, 4c); see the end of this note.

Four steps, one commit each: (1) break every rule ALONE on our stores, (2) research at each break,
full text and graded, (3) refine and recommend, (4) pre-register, then simulate. **Step 1 landed as d4a93269. Step 2 is added below it in its own commit. Neither carries a
recommendation.**

The eight candidate rules, as handed:

1. Two UTC stamps on every price (origin close, `observed_at`, and the basis); refuse an unknown origin.
2. A decision reads a bar only if its origin close AND its `observed_at` are both at or before the decision time.
3. Point-in-time storage of every fetch, never overwritten; replay reads as-of.
4. Venue-stamped sources first; equities only on a published hard limit.
5. Measure the delay chain per venue: arrival, decision, order, fill.
6. A per-venue latency budget gate.
7. Fills priced after the decision time plus the measured delay.
8. One reader for live and replay.

## Step 1 — each rule broken alone, on our stores

### 1.0 The stores and the scripts

All reads are of the live tree, read-only. Two scripts, committed with this step, reproduce every
figure below; their outputs are `artifacts/f14_latency_arrival.json` and
`artifacts/f14_latency_exposure.json`.

- `research/measure_f14_latency_arrival.py`, run with `--now 2026-11-19T15:40:00+00:00`. It reads the
  fetch-vintage log, `data/cache/vintages/*.jsonl`: 3,656 files, 330,371 rows, first row observed
  2026-10-16T13:25Z. Each row is one fetch: its `observed_at`, the series' `last` bar date, and the
  `change` against the fetch before. For each fetch it finds the newest bar whose source close
  (`bar_completeness.session_close_utc`; next UTC midnight on an always-open venue) had passed, and
  asks whether the vendor had served it.
- `research/measure_f14_latency_exposure.py`. It counts the cache sidecars, the creation loop's
  judged cells, the paper twin's consumed bars and the delay stores.

Excluded and why (the script prints each): 35,915 vintage rows carry no `observed_at` (written
before the field existed); 6,185 rows are on a venue with no calendar; 498 rows in two files are
stamped 2026-12-01, after the run (see 1.9).

### 1.1 What runs today (code, read at ed9010f2)

- **No engine cuts by arrival.** `adaptive_apex/research/stepping_view.py:61-62`:
  `if k > self._i: raise FutureRead(...)`, an index cut. `adaptive_apex/replay/aligned_series_replay.py:198`:
  `return [b for b, c in zip(bars, closes) if c <= t]`, a computed-close cut. Neither reads a fetch time.
- **One fetch time per FILE, none per bar.** `adaptive_apex/data_vendors/market_data.py:975`:
  *"`observed_at` is the fetch MOMENT (ISO UTC) and defaults to now at the write"*. A row of the CSV
  is `date,value`. `bar_completeness.py:75-76`: *"Everything in the cache today is the second wearing
  the first's name."*
- **The cache is overwritten.** `market_data.py:457-459`: *"The cache file is overwritten in place by
  design (addendum 132); this is the record of what each overwrite replaced, without keeping the bars."*
- **Live and replay read different sources, by ruling.** `scripts/loop_bars.py:158` reads broker bars
  (`bb.read_bars(...)`); the judge and the paper twin read the EODHD cache. Ledger addendum 1129:
  *"the live loop trades on the broker's own bars, and EODHD stays the feed the estate trains and tests on"*.
- **Delay is already gated at promotion.** `adaptive_apex/testing/promotion_judge.py:325-327`:
  *"such a cell waits on faster execution while its venue's delay is not proven under 15 minutes, and
  on finer data where it is FAST and the cell's horizon is under the hour"* (T2 conditions (f) and (g)).

### 1.2 The arrival curves (measurement A)

Share of fetches, made h hours after a bar's source close, at which the vendor did NOT yet serve
that bar. "late/fetches".

| Venue, series, vendor | 0-1 h | 1-2 h | 2-4 h | 4-8 h | 8-12 h | 12-24 h | later | Latest proven late |
|---|---|---|---|---|---|---|---|---|
| US daily, EODHD | 570/1,910 | 26/2,065 | 4/2,940 | 0/3,090 | 0/3,182 | 0/29,514 | 0/12,995 | 3.75 h |
| US 1h, EODHD intraday | 3,118/3,118 | 3,749/3,749 | 4,878/5,263 | 3,529/7,396 | 264/6,749 | 4/31,375 | 0/25,749 | 12.55 h |
| US 15m, EODHD intraday | 970/970 | 983/983 | 1,505/1,705 | 914/1,961 | 63/1,814 | 211/8,459 | 111/8,828 | 140.5 h |
| FX daily, EODHD | 53/606 | 22/397 | 0/551 | 0/1,340 | 0/1,288 | 0/3,806 | 0/1,396 | 1.79 h |
| Crypto daily, EODHD | 494/750 | 196/546 | 0/1,262 | 0/3,443 | 0/2,971 | 0/12,646 | 0/9,130 | 1.56 h |
| Crypto 1h, Binance klines | 0/517 | 0/464 | 0/984 | 0/1,915 | 0/1,925 | 0/2,604 | 0/8,384 | never late |
| Hong Kong daily, EODHD | 48/48 | 11/11 | 22/99 | 0/175 | 0/160 | 0/446 | 0/649 | 2.56 h |
| Australia daily, EODHD | 17/17 | 18/25 | 14/35 | 13/75 | 0/62 | 0/168 | 0/271 | 7.5 h |
| Korea daily, EODHD | 27/27 | 8/12 | 0/21 | 0/120 | 0/55 | 0/229 | 0/320 | 1.58 h |
| London 1h, EODHD intraday | 76/76 | 77/77 | 40/69 | 10/79 | 10/144 | 151/590 | 52/441 | 71.3 h |

Limits of this measurement, stated here because R4 clause (c) forbids reading a gap as a value:

- For an intraday file the vintage row keeps only the DATE of the newest bar
  (`fingerprint.py:225-226`, `last = body[-1][:10]`). The intraday rows above therefore read "any
  bar of that day present", from the session's close. They bound the day's LAST bar from below and
  say nothing about a bar earlier in the day.
- The curve is bounded by when we happened to fetch. A bucket with no fetches is unmeasured, not on time.
- 34 days of history, one vendor plan. It is a measurement of this window.

Two more readings from the same log:

- **The vendor serves an open daily bar.** A daily bar dated after the newest closed day was present
  at 4,160 of 9,384 FX fetches and 2,721 of 30,748 crypto fetches; 0 of 55,696 on US equities.
- **The vendor restates.** Fetches whose already-served bars changed (`CORRECTED`): FX daily 4,049 of
  10,402 (151 series; the count includes the 498 future-stamped rows of 1.9); US daily 2,573 of 58,788 (333 series); crypto daily 2,516 of 30,749 (76
  series). `BACK_ADJUSTED` (a split or dividend factor moved the past): US daily 552 fetches on 338
  series. Some `CORRECTED` rows are the open bar above being replaced by its final value; the log
  cannot separate the two, because it keeps digests and not bars.

### 1.3 What each rule could touch (measurement B)

- **Judged cells.** 6,883 on the creation ledger (57 passes, 6,826 failures). 2,884 are sub-day
  (15m, 1h, 4h, 8h): crypto 1,910, US 534, FX 326, others 114. All 51 dated passes are daily.
- **Fill plans on record.** 916 judged rows carry one: session venue next open 672, session
  close-plus-bound 151, continuous close-plus-bound 67, continuous close-plus-MEASURED-latency 26.
  Across them 6,481,444 bars priced executable and 280,962 fell back to the next close.
- **Sidecars.** 3,655 in the cache. Source-stamped close (`VENDOR_CLOSE_TIME`): 538, all Binance
  intraday. Calendar-inferred (`SESSION_CALENDAR`): 1,293. Grid convention (`UTC_GRID`): 1,760.
  `UNDETERMINED`: 49. `UNDECLARED` with no `observed_at`: 15.
- **The paper twin's own reads.** `data/tester/consumed_bars.jsonl`, 1,041 rows, dates only. In
  steady state a US daily bar was consumed the day it closed 132 times, a day later 71, two days
  later 29. (Lags of three days or more, 397, are the windows a strategy backfilled on entry.)
- **The delay stores.** Execution delay: 0 orders, both venues `WAITS_ON_EXECUTION`, as of
  2026-11-03, and the order journal does not exist. Publication lag: two frozen artefacts of
  2026-11-11 (Kraken OHLC 35 sightings, 0.37 to 3.65 s; IBKR history EURUSD 45 sightings, 7.33 to
  14.78 s). The tester's EODHD sightings: 30 rows, all from 2026-11-19, 5 `GOT` and 25 `NOT_YET`,
  and `testing/bar_refresh.py:50` says *"Shadow: nothing here reads it to decide."* Bar-loop ticks: 7 rows.

### 1.4 Rule 2, broken alone (first, as handed)

*A decision reads a bar only if origin close AND `observed_at` are both at or before the decision time.*

- **B2.1 — history has no `observed_at` to read.** The stamp exists per file, for the newest fetch,
  and in the vintage log from 2026-10-16 at day resolution. A series such as AMD.US holds 9,288 daily
  bars; at most 24 trading days of them have any arrival evidence. Alone, the rule either refuses
  every bar before 2026-10-16 (no replay, no judge) or runs on an IMPUTED arrival. An imputed arrival
  is rule 5's product, not rule 2's.
- **B2.2 — whose arrival?** The replay reads EODHD; the live sub-day loop reads broker bars, which
  arrive in seconds (1.3: 3.65 s and 14.78 s at most), while EODHD's US intraday bars are still
  missing at 4,878 of 5,263 fetches 2-4 h after the close. Applying EODHD's own arrival to a replay
  would charge 534 US sub-day cells a delay of half a day or more that the live reader never
  suffers. Applying none (today) is right only where the live reader is the broker. The rule does
  not say which reader's `observed_at` it means; arrival is a property of (source, reader), not of the bar.
- **B2.3 — on daily bars with a next-close or next-open fill, the rule changes nothing.** US daily:
  0 late of 48,781 fetches from 4 h on, and the next open is 17.5 h after the close. The 672
  next-open plans and the paper twin's next-close fill already sit beyond every measured arrival.
- **B2.4 — where it does bind on daily bars.** (a) Any same-close reading (`creation_screen` uses
  `SAME_CLOSE`): the bar cannot be observed at its own close, so the observed leg fails on every
  decision. (b) Daily bars on a continuous venue filled at close plus a bound of about an hour:
  crypto daily from EODHD was still missing at 494 of 750 fetches in the first hour and 196 of 546
  in the second. (c) Australia: late at 13 of 75 fetches 4-8 h after the close.
- **B2.5 — the origin leg alone is already false on some bars.** The vendor's open daily bar (1.2)
  carries a date whose close has not happened. `bar_completeness` declares it; `market_data.py:37-38`
  says *"The returned series is UNCHANGED"*, and only the readers that take the trusted prefix drop it.
- **B2.6 — a late value is not the same value.** A bar first seen at 01:00 and corrected at 06:00
  has two `observed_at`s. The rule speaks of one. Without rule 3 the earlier value is gone.

### 1.5 Rule 6, broken alone (second, as handed)

*A per-venue latency budget gate.*

- **B6.1 — nothing to budget against.** The chain's order and fill legs have 0 observations (1.3).
  A gate reading them alone reads UNMEASURED on every venue, and by R4 clause (c) that is no bound.
- **B6.2 — the gate largely exists.** T2 conditions (f) and (g) already hold a cell while its
  venue's delay is unmeasured, and then until it is proven under 15 minutes (1.1). A second gate
  would duplicate them (the pre-adoption checklist's *"an existing module it duplicates"*).
- **B6.3 — what (f) and (g) do NOT budget is arrival.** `runtime/publication_lag.py:5-6`: the
  declared delay bound *"names only the poll and the accept-to-fill"*. `t2_live_run._decision_bar`
  reads the EODHD daily cache. A US daily bar is late at 570 of 1,910 fetches in the first hour.
  A send inside that hour decides on the previous day's bar: not a lookahead, a silent one-day
  delay that no gate counts. That is the open part of rule 6.
- **B6.4 — the budget cannot come from one strategy.** CL-762 measured it
  (`research/R-CL762-four-step-redo.md`, step 4c): *"no reading of one strategy's curve places the
  crossing reliably at the estate's trade counts"*; the isotonic reading was late on up to 60% of
  draws. A budget in bars of edge per strategy is the dial that was overturned. A budget would have
  to be per venue and per horizon, in seconds, which is what (g)'s 15 minutes already is.
- **B6.5 — the record the gate would trust is not refreshed.** CL-869:
  *"`data/live/execution_delay.json` is refreshed by no loop"*; its `as_of` reads 2026-11-03.

### 1.6 Rule 1, broken alone

- **B1.1 — "refuse an unknown origin" refuses little, and the wrong thing.** Only 49 sidecars are
  `UNDETERMINED` and 15 `UNDECLARED`. The larger weakness is not unknown origins but INFERRED ones:
  1,760 sidecars rest on the UTC grid and 1,293 on a calendar. The rule's wording passes them all.
- **B1.2 — the stamps exist per file, not per price.** One `origin_close` and one `observed_at`
  describe the newest bar only. "Every price" means per row, which the CSV (`date,value`) cannot hold.
- **B1.3 — the intraday origin is a convention the data contradicts in one place.** AMD.US 1h's last
  bar is stamped 21:00 and declared to close 22:00 UTC (`UTC_GRID`, open stamp plus interval), an
  hour after the US session closes at 21:00. Not routed further in this step; carried to step 2.
- **B1.4 — aux series have no stamp at all (CL-856).** The rule as worded covers prices; the aux
  store is keyed by reference date only, and `load_aux` says *"THESE ARE REVISED SERIES"*.

### 1.7 Rule 3, broken alone

- **B3.1 — it cannot be applied backwards.** Bars served before the rule starts were overwritten;
  the log keeps digests. As-of replay would exist only from its first day, so every judged window
  today (years of history) would still read the current, restated series.
- **B3.2 — the restatement it guards against is real and frequent** (1.2): 333 US daily series
  corrected in 34 days. Alone, storage records this; it does not say which vintage a decision may read.
- **B3.3 — size.** The vintage log already holds 330,371 rows for 34 days. Storing bytes per fetch
  for 3,655 series, of which most fetches read `SAME` (71,128 of 115,046 daily rows), needs a
  store-on-change design; a naive copy per fetch does not survive. Not costed in this step.
- **B3.4 — back-adjustment makes "as-of" two questions.** A split factor rewrites the whole past
  (338 US series). An as-of reader must choose between the prices as then printed and today's
  adjustment of them; `research/held_book.py` already picks a file for an adjusted reader.

### 1.8 Rules 4, 5, 7 and 8, each broken alone

**Rule 4 (venue-stamped sources first).**
- B4.1 — only 538 of 3,655 series have a source-stamped close, all crypto intraday from Binance.
  For every equity and FX series the vendor states no close time; "first" has nothing to prefer.
- B4.2 — "equities only on a published hard limit" is already the ruled posture (addendum 768,
  CL-62: KRX at 15:30:30, five venues withheld). The rule re-states a settled ruling; it adds nothing alone.

**Rule 5 (measure the chain).**
- B5.1 — three of four legs cannot be measured yet: 0 orders, no journal (1.3).
- B5.2 — the arrival leg has two writers already (`publication_lag`, `bar_refresh`) and a third,
  unintended one, the vintage log, which is the only one with volume (330,371 rows against 30 and 80).
  A new measurement would be a fourth.
- B5.3 — the vintage log's arrival is censored by our own fetch schedule and, intraday, by the
  date-only `last`. Measuring alone, without fixing what is recorded, keeps both limits.

**Rule 7 (fills priced after decision plus measured delay).**
- B7.1 — it is built for sub-day cells on continuous venues, and only 26 of 916 recorded plans could
  use a MEASURED delay; 218 used the declared a-priori bound (`DELAY_BOUNDS`: 3,660 s IBKR, 3,600 s
  Kraken), because the measurement does not exist.
- B7.2 — a daily decision gets no delay (`fill_convention.py:1022`: *"a daily decision: the twin
  fills it at the next close"*). For 3,496 daily failures and all 51 daily passes the rule moves nothing.
- B7.3 — pricing a delayed fill needs finer bars; 280,962 bars already fell back to the next close
  for want of them.
- B7.4 — the delay it adds starts at the bar's close, not at the bar's arrival (B6.3).

**Rule 8 (one reader for live and replay).**
- B8.1 — it re-opens a settled ruling (addendum 1129, quoted in 1.1): two sources, by decision.
- B8.2 — one reader over EODHD would put the live loop on bars that arrive hours late (1.2); one
  reader over broker bars would leave the judge without history (the broker artefacts are 35 and 45
  sightings from one evening).
- B8.3 — what the estate has instead compares SERIES, not readers: `proxy_fidelity`
  (`:22-23`, *"The difference between two shadows is therefore the SERIES and nothing else"*), 58 rows.
  No store compares the bar the live loop read with the bar the replay later read for the same instant.

### 1.9 Found on the way, not part of the eight

- 498 vintage rows (249 each in `CHFZAR_FOREX_daily.jsonl` and `X_FOREX_daily.jsonl`) are stamped
  `2026-12-01T00:00:00+00:00`, after the run. `X_FOREX` is not a real pair. This looks like a test
  or gate writing to the live store; it is NOT yet routed through R4 and no defect is claimed here.
  `scripts/mc_cl686_vintage_residue.py` already classes rows observed after the run as residue.

### 1.10 Step-1 summary (no recommendation; that is step 3)

| Rule | Breaks alone because | Moves on our stores |
|---|---|---|
| 2 | no arrival stamp exists for history; it does not say WHOSE arrival (training vendor hours late, broker seconds) | nothing on daily next-open or next-close; same-close screens, crypto daily on a 1 h bound, and 2,884 sub-day cells depending on the reader chosen |
| 6 | order and fill legs unmeasured; (f) and (g) already gate; a per-strategy budget was overturned (CL-762) | the arrival leg only: a send inside the first hour after a US close decides a day stale |
| 1 | refuses 64 files and passes 3,053 inferred ones; stamps are per file | nothing until stamps are per row |
| 3 | cannot reach back; alone it stores and does not decide | 333 US daily series corrected in 34 days are unrecoverable today |
| 4 | no venue stamp exists for 3,117 series; the equity half is already ruled | nothing new |
| 5 | three legs have 0 observations; arrival already has three writers | nothing; it is a measurement |
| 7 | built already for sub-day; daily gets no delay; measured delay absent | 26 plans on a measured delay, 218 on an a-priori bound |
| 8 | re-opens addendum 1129; neither single source serves both | no store compares live-read and replay-read bars |

What step 1 did NOT measure: the Sharpe effect of any rule on any cell (step 4's, after a
pre-registration); the arrival of an individual intraday bar; any order or fill delay.

## Step 2 — the sources at each break, graded

**How these were read.** Two research legs found candidates. Their quotes came through a fetch
tool's extraction, so none was taken from them. Each source below was then downloaded whole
(2026-11-19), its text extracted locally (`pdftotext`, or the page's own HTML), and every quote
searched for in that text and read in its surrounding passage. A quote that was not found in the
source's own text is not used. This is full text obtained and each quoted passage read in context;
it is not a cover-to-cover reading of each paper, and the scope lines say what was not read.

| # | Source | Grade | Read | Bears on |
|---|---|---|---|---|
| S1 | Croushore & Stark, "A Real-Time Data Set for Macroeconomists", Philadelphia Fed WP 99-4 (1999); the working paper of the 2001 J. Econometrics article | A | full text obtained; sections I, V, VI read at the quotes | B3, B2.6 |
| S2 | Ljungqvist, Malloy & Marston, "Rewriting History", J. Finance 64(4), 2009 | A | full text obtained; abstract, introduction read at the quotes | B3.1, B3.2 |
| S3 | Akey, Robertson & Simutin, "Noisy Factors", working paper (2023/2024) | A-pending (working paper) | full text obtained; introduction read | B3.4 |
| S4 | Fama & French, "The Cross-Section of Expected Stock Returns", J. Finance 47(2), 1992 | A | full text obtained; section I.A read | B2.1 |
| S5 | Akidau et al., "The Dataflow Model", PVLDB 8(12), 2015 | B (Google; sells Cloud Dataflow) | full text obtained; sections 1.3, 2.3 read | B2.2, B2.6, rule 1 |
| S6 | Kulkarni & Michels, "Temporal features in SQL:2011", SIGMOD Record 41(3), 2012 | B (IBM; sells DB2) | full text obtained; section on system-versioned tables read | B3 |
| S7 | Croushore, "Frontiers of Real-Time Data Analysis", Philadelphia Fed WP 08-4 (2008); a survey | A (secondary) | full text obtained; forecasting section read | CONTRARY, B3 |
| S8 | Kurth, Eisler, Rej & Bouchaud, "Is Trend Still Your Friend?", arXiv 2607.01550 | B (preprint; two authors at Capital Fund Management, which sells trend funds) | HTML full text; section 4.1 read | CONTRARY, B2.4, B7.2 |
| S9 | "Generative AI for Stock Selection", arXiv 2602.00196 | E (unreplicated preprint) | HTML full text; sections 3.2, 5.5 and Table 10 read | B2.4, B7.2 |
| S10 | QuantConnect LEAN documentation, "Timeslices" and "Live Trading Reconciliation" | B (sells a backtest and live-trading platform) | both pages read at the quotes | B2, B7, B8 |
| S11 | backtrader documentation, "Broker" | C (a tool's own specification; no measurement) | page read at the quote | B2.4 |
| S12 | Zipline API reference, `BarData.history` | C (a tool's own specification) | passage read | B3.4 |

**NOT USED, because not obtained in full text:** Perold (1988); Lo & MacKinlay (1990, already cited
from its abstract in `contracts/origin_time.py`); Bailey, Borwein, López de Prado & Zhu (2014);
Budish, Cramton & Shim (2015); Nagel (2012); Baron et al. (2019); Babbedge & Kerson (2019);
Scholtus & van Dijk (2012); the S&P "Point-In-Time vs. Lagged Fundamentals" paper (the download
returned a redirect page); Croushore & Stark (2001) and Croushore (2011) in their journal texts.
Not carried from any earlier note.

### What the full texts say, by break

**B3 (overwritten cache, restatement) — the literature's name for it is the vintage.**
- S1: *"We refer to each data set corresponding to the information set at a particular date as a
  'vintage'"*, and *"Basing estimates of policy reaction functions on the latest version of the data
  is likely to be misleading."* Scope: US quarterly macro aggregates. Not prices.
- S2: across seven downloads of one vendor's database, *"between 6,580 (1.6%) and 97,582 (21.7%) of
  matched observations are different from one download to the next"*, and *"3-day event returns to
  upgrades average 3.02% on the 2007 tape but only 2.30% on the 2004 tape"*. Scope: analyst
  recommendations, US equities, 2000-2007. The closest published analogue to our vendor's silent
  restatement, and it is not price bars.
- S6: the storage rule itself, *"any update or delete of a row must automatically preserve the old
  state of the row before performing the update or delete."* A specification, no measurement.
- S5 on a value that changes after it was first emitted: *"a retraction for the previous value will
  be emitted first, followed by the new value"*. That is B2.6's two `observed_at`s, named.

**B3.4 (back-adjustment).**
- S3: *"the average HML return is 0.57% per year higher in the 2022 vintage than the 2005 vintage"*,
  and *"The bulk of these changes cannot be explained by updates to the underlying raw data."* The
  restatement there is the producer's METHOD moving, not the raw data. Scope: monthly factor files.
- S12 states one convention: history *"adjusted for splits, dividends, and mergers as of the current
  simulation time."* No measurement of the error of either choice was obtained.

**B2.1 (no arrival stamp for history) — an imputed lag is accepted practice, with a known failure.**
- S4: *"The 6-month (minimum) gap between fiscal yearend and the return tests is conservative"*, set
  against a 90-day filing rule that *"on average 19.8% do not comply"* with (second-hand there, from
  Alford, Jones & Zmijewski 1992, not fetched). The convention is: pick a lag at or beyond the
  observed tail of arrival, not at its centre. Scope: annual accounting data. It covers WHEN a value
  is seen; it does not undo a restated value.

**B2.2, rule 1 (two times, whose clock).**
- S5: *"Event Time, which is the time at which the event itself actually occurred"* and *"Processing
  Time, which is the time at which an event is observed at any given point during processing within
  the pipeline"*. Processing time is defined at a point IN A PIPELINE, so it is the reader's, not the
  datum's: B2.2 in the source's own words.
- S5 on trusting an estimate of arrival: watermarks *"are sometimes too fast, meaning there may be
  late data that arrives behind the watermark."* An imputed arrival bound will sometimes be wrong
  on the unsafe side; the source's remedy is to handle late data explicitly, not to assume none.

**B2.4, B7.2 (does a day of delay matter on daily bars) — the sources DISAGREE.**
- S9, Table 10 (2,500 US equities, daily, 2019-2024): Sharpe 1.88 at lag 0, 1.22 at lag 1, 0.58 at
  lag 5 for the baseline; the paper says *"Lag 0 is not implementable due to timing constraints."*
  One unreplicated preprint (E): a same-close reading overstated a next-day one by about a third.
- S8, the contrary source (about 100 futures, daily, 1995-2025): *"Recomputing the PnL with positions
  executed at the same day's close ... produces equally flat post-2008 returns, even without costs."*
  There, removing the one-day lag changed nothing.
- Our own stores sit between them: R-CL762's curves show capture at delay 0 against delay 1 falling
  from 878 to 362 bps on one strategy and from 548 to 533 on another. The effect is per strategy,
  which is step 1's B6.4 again.
- S11 names the same-close fill: *"This is actually \*cheating\*, because the bar is \*closed\* and any
  order should first be matched against the prices in the next bar"*.

**B7, B8 (delayed fills, one reader).**
- S10: *"To avoid look-ahead bias, you can only access data from before this Time Frontier."* and
  *"In backtests, orders fill immediately. In live trading, they are sent to your brokerage and take
  about half a second to execute."* and *"Algorithms usually perform differently between backtesting
  and live trading over the same time period."* A vendor with ONE code path for both still lists
  data and fill differences; one reader does not by itself make the two agree. The half second is
  the vendor's statement, not a measurement.

**The contrary reading on vintages (S7, and inside S1 and S2).**
- S7: *"sometimes such a difference in the data matters, but other times it makes no difference"*,
  and *"the predictability of revisions may be small relative to the forecast error."*
- S1: *"the vintage of the data set doesn't matter very much, at least at lower frequencies."*
- S2: *"the three tests we examine are generally not overturned directionally across the tapes"*.
- Read together: restatement moves MAGNITUDES more reliably than it flips CONCLUSIONS. Whether it
  flips a pass or a fail at our gates is not answered by any source; it is step 4's to measure.

### What step 2 changes against step 1

1. **Rule 6 has no source.** Neither leg found a "latency budget" as a published practice for bar
   strategies, under that name or another. B6 stands on our own stores and CL-762 alone.
2. **No source measures our case**: daily or intraday price bars that arrive hours late and are
   silently restated by a vendor. S2 is the nearest and is about recommendations. The vintage log
   measured in step 1 is the only evidence on it, here or (as far as two legs found) in print.
3. **The imputed lag of B2.1 has a pedigree and a rule of thumb** (S4: conservative, beyond the
   tail), and a named failure (S5: an arrival estimate is sometimes too fast).
4. **Step 1's B2.3 ("nothing moves on daily next-close") is consistent with S8 and not with S9.**
   The sources do not settle it; the size is strategy-specific.
5. **The 498 future-stamped vintage rows of 1.9 are routed** (R4 step 2, the code's own comment):
   `market_data.py:560-561` names *"the frozen, committed list of the rows the old shared-folder key
   (CL-483) wrote"*, ruled under CL-686 (ledger 0266d802). Known residue, not a new fault.

## Step 1b — the refined options, broken on our stores (before any recommendation)

Reading steps 1 and 2 together produces options the eight rules did not name. The method requires
each to be broken on the stores in its own commit before step 3 may recommend it. Script:
`research/measure_f14_latency_refined.py`; output `artifacts/f14_latency_refined.json`. One code
reading is added (O-C).

**O-A — keep the replaced bars only when a fetch CHANGES them** (rule 3, forward only; S6's
*"preserve the old state of the row"*). Charged at the year-block grain the fingerprint already
has, over the vintage log's 35 days:

| Files | A copy per fetch | Changed year blocks only |
|---|---|---|
| daily | 11.2 GB | 0.45 GB |
| ohlcv | 2.18 GB | 0.26 GB |
| 1h | 62.45 GB | 16.28 GB |
| 15m | 82.87 GB | 36.01 GB |

The whole cache today is 6.6 GB.
- Holds on daily and ohlcv: 0.71 GB in 35 days, about 20 MB a day.
- **Breaks on intraday**: 52 GB in 35 days. The crypto intraday files read `BACK_ADJUSTED` on nearly
  every fetch (33,204 of 33,529 on 1h) because their window slides, so a year block is rewritten each
  time. Intraday would need a per-row delta, a different design, not costed here.
- It still cannot reach back (B3.1): it starts the day it is switched on.

**O-B — an arrival bound per (the LIVE reader's source, interval) on the replay's cut** (rule 2,
with B2.2 answered by S5: processing time belongs to the reader). The bound is taken beyond the
measured tail, as S4 does.

| Venue, daily, EODHD | Latest hour the bar was proven missing | Hours to the next close |
|---|---|---|
| US | 3.75 | 24 |
| Australia | 7.5 | 24 |
| London | 2.88 | 24 |
| Hong Kong | 2.56 | 24 |
| FX | 1.79 | 24 |
| Korea | 1.58 | 24 |
| Crypto | 1.56 | 24 (UTC grid) |
| Canada | 1.01 | 24 |

- **It binds nowhere on today's stores.** Every daily decision is filled at the next close
  (`fill_convention.py:1022`) or the next open, hours beyond every measured tail. Every sub-day live
  decision reads broker bars, measured at 3.65 s and 14.78 s at most against declared bounds of
  3,600 s and 3,660 s.
- So as a correction to past verdicts it moves nothing. What it would be is an INVARIANT: a check
  that fails the day a cell's fill is brought closer to its close than its reader's arrival tail
  (a same-close reading, or a daily bar filled an hour after the close from a vendor that needs 1.79).
- Its break: the bound is an estimate from 35 days and from our own fetch schedule. S5: such a
  bound is *"sometimes too fast"*. Australia's 7.5 h rests on 653 fetches.
- Where the live reader's source has no measurement at all, the bound is UNMEASURED, and by R4
  clause (c) that is not zero.

**O-C — count a stale decision bar at the live daily send** (rule 6's open part, B6.3).
- Code read: `scripts/t2_live_run.py` `_decision_bar` returns *"the newest cached daily bar on or
  before `on` that had CLOSED by `at_epoch` (the send time)"*. It does not ask whether a newer
  session had closed that the cache does not hold.
- **Correction to B6.3.** B6.3 said no gate counts the staleness. That is too strong: the journal
  row carries `bar_close` from that same bar, and `runtime/execution_delay` measures the fill from
  it. A stale bar therefore reads as a delay of a day or more, the venue reads SLOW, and condition
  (g) holds the cell. The staleness is counted, indirectly, once orders exist. What is missing is
  only its NAME: the record cannot tell a slow venue from a late vendor.
- On the stores: 0 orders, so neither the indirect count nor a named one has ever fired.

**O-D — read arrival from the vintage log, with the newest bar's FULL stamp** (rule 5 without a
fourth writer; B5.2, B5.3). Fetches per series per day: daily median 2 (p90 5), ohlcv 1 (2), 1h 6
(9), 15m 2 (3).
- At two to six fetches a day the log places an arrival within hours, not minutes. That is enough
  to bound a daily bar against a next-close fill and not enough to bound a 15-minute bar.
- It measures the TRAINING vendor only. The live sub-day reader's arrival already has its own
  writer (`publication_lag`, from broker polls every 2 to 5 s).
- The stamp is one field (`fingerprint.py:225-226` keeps `[:10]`); nothing that reads `last` today
  reads a time from it (`holder_restatement` places a vintage by `fetched_on`).

**O-E — record the bar the live loop READ beside the bar the vendor later serves for the same
instant** (rule 8 without re-opening addendum 1129; B8.3).
- No store holds a live-read bar's value today: `data/loop_state/bar_ticks.jsonl` has 7 rows and
  carries times, not prices. Nothing to break it on. It is an experiment, not a measured option.

### Step-1b summary

| Option | Holds | Breaks |
|---|---|---|
| O-A store on change | daily and ohlcv, about 20 MB a day | intraday, 52 GB in 35 days; cannot reach back |
| O-B reader's arrival bound on the cut | as an invariant | moves no verdict today; the bound is a 35-day estimate |
| O-C name a stale decision bar | already counted indirectly through the delay record | 0 orders, never exercised |
| O-D arrival from the vintage log | daily, hours resolution | sub-day resolution; training vendor only |
| O-E live-read against vendor bar | nothing measured | no store to test on |

## Step 3 — refine, and the recommendation with its reasons (BEFORE any pre-registration)

Nothing below is ruled. Each recommendation is an ask that step 4 must first fail to overturn.

### 3.1 What the eight rules reduce to

Steps 1, 2 and 1b sort the eight into four kinds.

- **Already built or already ruled; adopt nothing new.** Rule 4 (addendum 768 and CL-62 rule the
  equity half; no venue stamp exists to prefer for 3,117 series). Rule 7 (delayed fills are built for
  sub-day cells and wait on a measured delay; a daily decision fills at the next close).
- **Conflicts with a settled ruling.** Rule 8 against addendum 1129. Not recommended. O-E is its
  honest remainder and is an experiment (grade E), with no store to test it on yet.
- **True, and moving nothing today.** Rule 2. On our stores no decision is filled before its
  reader's bar could have arrived (1b, O-B). The risk is a future cell, not a past verdict.
- **Missing, and cheap where it is feasible.** Rules 1, 3 and 5 are one gap seen three ways: the
  estate does not RECORD what it was served and when, at a grain a later check can use. Rule 6's
  open part (arrival) is the same gap at the live send.

### 3.2 The recommendations

**R-F14L-1 — keep what a fetch replaces, on daily and ohlcv files only (O-A).** When a fetch
changes bars already served, the replaced year blocks are kept beside the vintage row that records
the change; a `SAME` fetch keeps nothing. Intraday files are excluded until a per-row design is costed.
- Reasons: the vendor changed served bars on 333 US daily series in 35 days (step 1) and today no
  value a past decision read can be rebuilt; S1 and S2 (A) show restated data moves measured
  effects; the cost is about 20 MB a day against 52 GB for the intraday half, which is why that
  half is cut.
- Known limits: forward only; S7's contrary reading (restatement often moves magnitude, not
  conclusion) means its value to a VERDICT is unproven. It is recommended as a record, at a
  record's price, not as a gate.

**R-F14L-2 — the vintage log keeps the newest bar's full stamp, and EODHD's arrival is summarised
from it by the existing `publication_lag` reader (O-D).** No new writer, no new store.
- Reasons: the log is the only arrival record with volume (330,371 rows against 30 and 80), and
  one truncation (`[:10]`) is what stops it bounding an intraday bar; B5.2 forbids a fourth writer.
- Known limits: hours of resolution at two to six fetches a day; the training vendor only.

**R-F14L-3 — an arrival invariant on the replay's cut, not a re-judging (rule 2 as O-B).** For
each judged cell, the fill's instant must be at or after the bar's source close PLUS the arrival
bound of the source its LIVE reader would use, the bound taken as the distribution-free upper
bound the delay record already uses (`execution_delay.quantile_upper_bound`). A cell that fails
is REPORTED with the reader and the shortfall; an UNMEASURED source fails as unmeasured, never as
zero. It gates nothing until ruled to.
- Reasons: S5 puts the observation clock with the reader, which answers B2.2; S4 gives the
  convention (a bound beyond the tail); it binds nowhere today (O-B), so adopting it re-judges
  nothing, and it turns "no cell fills inside its reader's arrival tail" from a fact nobody checks
  into one that is checked on every judgement.
- What the mechanism does that no check requires (R3): it names the READER a verdict assumes. No
  record carries that today.
- Known limits: a 35-day estimate, censored by our own fetch times; S5's *"sometimes too fast"*.

**R-F14L-4 — no new latency gate; the live daily send names a stale decision bar (rule 6 as O-C).**
The send records whether the bar it decided on is the newest bar whose session had closed, and the
delay record reports "late vendor" apart from "slow venue".
- Reasons: (f) and (g) are the gate (B6.2); CL-762 overturned a per-strategy budget (B6.4); no
  source describes a latency budget for bar strategies (step 2, point 1); the only uncounted leg is
  arrival, and 1b showed it is counted indirectly but cannot be told apart.
- Known limits: 0 orders exist, so it cannot be measured on the stores, only planted.

**Not recommended:** rule 8 as worded; a second latency gate; any per-strategy delay budget; any
re-judging of past verdicts on an imputed arrival (B2.1: an imputed stamp for 9,264 of AMD's 9,288
bars would be a number chosen a priori dressed as a measurement).

**F14's own rows, where the mechanism is the same.**
- CL-856 (aux rows carry no availability time) is rule 1's gap on the aux store. R-F14L-3's
  invariant would cover it only if each aux family declared a reader and an arrival bound; that is
  the same mechanism and is carried into step 4 as a world, not assumed.
- CL-787 (nothing calls `vendor_slo`), CL-811 and CL-858 (the breadth cache has no refresh) are
  not the same mechanism. They stay their own builds.

### 3.3 What step 4 must be able to overturn

Step 4 is a fresh pre-registration, committed before any gate code. Its worlds are drawn from the
measured arrival curves of step 1 and the fetch cadence of 1b. It must be able to FALSIFY, not rank.

- **R-F14L-3, the invariant.** Plants: a daily cell filled an hour after the close from a reader
  whose bar needs 1.79 h; a same-close cell; an aux-fed cell whose value is published the next
  morning (CL-856); a cell whose reader is unmeasured. Healthy twins: next-close daily; sub-day on a
  broker reader. It is overturned if it misses a plant, or if it refuses healthy cells at a rate
  the pre-registration fixes in advance, when the bound is estimated from only 35 days of fetches
  at our cadence (the S5 failure, simulated: true arrival tails longer than the estimate).
- **R-F14L-2, arrival from the log.** Overturned if, at two to six fetches a day, the bound it
  yields under-covers the true tail more often than the pre-registered rate. This is the test of
  whether the log is a usable arrival measurement at all, and it can fail.
- **R-F14L-1, store on change.** Overturned if a replay rebuilt from kept blocks does not
  reproduce the series as served on a planted restatement, or if the kept bytes on a world drawn
  from the measured change rates exceed the pre-registered budget.
- **R-F14L-4, the stale bar's name.** Overturned if the named reading cannot separate a late vendor
  from a slow venue on planted journals.
- Scenarios the research named that the worlds must include: late data behind the bound (S5), a
  restated value after first use (S2), a producer's method change (S3), and the contrary case where
  none of it moves a verdict (S7, S8), which must read as "moves nothing" and not as a pass.
- The pre-adoption checklist, to be answered in step 4: reused holdout (none is read), hindsight
  labels (the arrival bound is estimated on data before the cells it checks), small N per cell
  (Australia 653 fetches), uncounted trials, cost differences (none charged), a settled ruling
  re-opened (1129: no), an existing module duplicated (`publication_lag`, `bar_refresh`,
  `execution_delay`, (f) and (g): each is reused, none rebuilt).

## Step 4a — FRESH pre-registration (committed before the gate script exists)

**Gate:** `scripts/mc_f14_lookahead_latency.py`. It is written AFTER this commit and committed
alone, with its blob named in the commit message, before its first scored run. Results are a
third, separate commit.

**Shipped code the gate runs through, pinned by blob.** The gate refuses to run if any differs.
- `adaptive_apex/series/fingerprint.py` blob `049ba625b1fd624d7df22232cd035b63d7e89921`
  (`fingerprint_text`, `locate`, the change kinds and year blocks R-F14L-1 stands on).
- `adaptive_apex/runtime/publication_lag.py` blob `c7f168af9e9fb622180edcfdbc7869ffe46a0c76`
  (`Sighting`, `observed_lags`, `summarise`: R-F14L-2's reader).
- `adaptive_apex/runtime/execution_delay.py` blob `26b38f88f8220ee52500557e915f8d474d07e072`
  (`quantile_upper_bound`: R-F14L-3's statistic).

None of the four recommendations is built. Each is a REFERENCE mechanism inside the gate script,
written to the wording of step 3, standing on the shipped functions above. The gate tests whether
the mechanism as recommended can work; it proves nothing about a build that does not exist.

**Seeds.** Fixed: `1411`, `20261119`. Fresh: `9057`, declared now and run once, after the fixed
seeds. **Replications:** 200 per world per seed.

### Worlds for R-F14L-2 and R-F14L-3 (arrival)

A source's bars close once a day at a fixed hour. Each bar's TRUE arrival lag is drawn from one of
four shapes, set from step 1's curves (derived from data, `artifacts/f14_latency_arrival.json`):

- **FAST** (US daily): lognormal, median 0.4 h, 99.9th percentile 3.75 h.
- **SLOW** (US intraday, from the session close): lognormal, median 4 h, 99.9th percentile 12.5 h.
- **HEAVY** (London and Hong Kong intraday tails): FAST for 97 of 100 bars; the other 3 arrive
  uniformly between 24 and 70 h. The 0.03 is chosen a priori, above the 0.02 tolerance below, so
  that the world is a true positive for a tail a p90 statistic cannot see.
- **DRIFT**: FAST during the estimation window, SLOW after it. Reported, NOT gated: no bound
  estimated on the past can cover a source that changes, and the figure is recorded as the limit.

We fetch **f** times a day at uniform random instants, f in {2, 6} (1b's medians), over an
estimation window of **D** days, D in {35, 120} (35 is what the stores hold; 120 is chosen a
priori as what four months would hold). A bar's SIGHTING is the first fetch at or after its
arrival, minus its close, built as `publication_lag.Sighting` rows and read through
`observed_lags`. Two readings of the bound, named now, none added after:

- `p90_upper_bound`: `quantile_upper_bound(sightings, 0.90)`, the step-3 recommendation;
- `max_sighting`: the largest sighting, S4's "beyond the tail" convention.

**Cells checked against the bound** (the invariant flags a cell iff its fill offset, in hours after
the bar's close, is below its reader's bound; an UNMEASURED reader is flagged as unmeasured):

| Cell | Fill offset | Reader | Is it a plant? |
|---|---|---|---|
| next close | 24 h | FAST, SLOW | healthy |
| next open | 17.5 h | FAST, SLOW | healthy |
| next open | 17.5 h | HEAVY | PLANT (3 bars in 100 arrive after the fill) |
| same close | 0 h | any | PLANT |
| close plus an hour | 1 h | SLOW | PLANT |
| aux value published next morning, read at its reference close (CL-856) | 0 h | a declared aux reader with a 14 h lag | PLANT |
| the same aux value, no reader declared | 0 h | none | PLANT (must flag as UNMEASURED) |
| any cell whose reader has fewer sightings than `publication_lag.min_observations()` | any | under-observed | PLANT (must flag as UNMEASURED) |

**Metrics.** For each (shape, f, D, reading): `miss` = share of replications in which a plant is
not flagged; `false_refusal` = share in which a healthy cell is flagged; `residual` = among passed
cells, the true share of bars that arrive after the fill; `coverage` = the true share of fresh
bars (drawn after the window, same shape) that arrive at or before the bound.

**FALSIFICATION.**
- **R-F14L-2 (the log as an arrival measurement) is OVERTURNED** if, in any stationary world
  (FAST, SLOW, HEAVY), `coverage` under `p90_upper_bound` is below **0.85** on average over
  replications. 0.85 is chosen a priori: the statistic claims the 90th percentile, and 0.05 is
  allowed for our fetch times censoring the sightings.
- **R-F14L-3 (the invariant) under `p90_upper_bound` is OVERTURNED** if any of:
  - **F3-a:** some plant has `miss` above **0.05**;
  - **F3-b:** some healthy cell has `false_refusal` above **0.05**;
  - **F3-c:** some passed cell has mean `residual` above **0.02** (one bar in fifty read before it
    could have arrived; chosen a priori).
  If it is overturned and `max_sighting` passes F3-a, F3-b and F3-c, the ask changes its statistic
  to `max_sighting`. If neither passes, the ask becomes REPORT ONLY, with the residual stated and
  no pass or fail word. Both 0.05s are chosen a priori: one wrong word in twenty.
- DRIFT's `coverage` and `miss` are recorded beside these and decide nothing.

### Worlds for R-F14L-1 (keep what a fetch replaces)

A daily series of 12 years (about 3,000 bars) is fetched 70 times (35 days at 1b's median of 2 a
day). Each fetch's change is drawn at the US daily rates measured in step 1 (derived from data):
SAME 0.69, EXTENDED 0.24, CORRECTED 0.044, BACK_ADJUSTED 0.009, RESPANNED 0.002, the remainder
SAME. A CORRECTED fetch rewrites one to three bars, in the newest year with probability 0.9 and in
an older year otherwise; a BACK_ADJUSTED fetch rescales every bar before a random date; a RESPANNED
fetch drops the first year. Change is detected with `fingerprint.locate`, as shipped.

The reference mechanism keeps, on each fetch whose history differs, the replaced lines of every
changed year (the whole old file on RESPANNED). The as-of reader rebuilds the series as served at
any earlier fetch from the current file, the kept blocks, and each vintage row's `last`.

- **F1-a: OVERTURNED** if any as-of rebuild differs by one byte from the series served at that
  fetch, in any replication.
- **F1-b: OVERTURNED** if the mean kept bytes exceed **25 KB per series per day**. Basis: 1b
  measured 0.71 GB over 35 days on 1,761 daily and ohlcv series, about 11.5 KB per series-day;
  25 KB is roughly twice that, chosen a priori as the room a budget should leave.
- **Plant (must read RED):** a mechanism that keeps only the newest year's replaced lines. It must
  fail F1-a on a back-adjustment or an old-year correction.

### Worlds for R-F14L-4 (naming a stale decision bar)

Synthetic journals of daily sends over 120 calendar days with weekends and 4 holidays. Each send
has a send time, the decision bar the cache held, and a fill time. Four planted states, 0.25 each:
late vendor (the newest closed session's bar had not arrived; venue fills in 5 s), slow venue (bar
fresh; fill after 20 minutes), both, neither. Send times fall uniformly in the first 6 h after a
session close or before the next open, including Monday and post-holiday mornings. Two readings,
named now:

- `calendar_now`: stale iff a session close later than the decision bar's lies at or before the
  send time, by a calendar that knows weekdays but not the 4 holidays, which is all a calendar
  without a holiday table can know;
- `retrospective_vintage`: stale iff a LATER fetch of the same series shows a bar newer than the
  decision bar whose close is at or before the send time (R-F14L-2's log).

- **F4-a: a reading is OVERTURNED** if its false-stale rate exceeds **0.01** or its missed-stale
  rate exceeds **0.01** (chosen a priori: the name is only worth recording if it is nearly never
  wrong). If both readings are overturned, R-F14L-4 is withdrawn and the indirect count through
  the delay record (1b, O-C) stands alone.

### Confirmation, invariants, and what is NOT tested

- The fresh seed must agree with the fixed seeds on every overturn-or-stand verdict. A
  disagreement is recorded as UNSTABLE for that criterion and goes to Hussain as such. Nothing is
  re-tuned after a run.
- **I1:** each plant row named above reads RED where the criteria say it must. **I2:** the blob
  pins match. **I3:** a repeated seed reproduces every figure.
- NOT tested, and said so in the results: the effect of any rule on any strategy's Sharpe (no
  verdict is re-judged; step 1b found the invariant binds nowhere today); intraday storage; rule 8.
- Scenario coverage against step 2: late data behind the bound is HEAVY and DRIFT (S5); a restated
  value after first use is the CORRECTED world (S2); a producer's method change is BACK_ADJUSTED
  (S3); the contrary case, where nothing moves, is the healthy cells, which must read "not flagged"
  and are counted as such, not as passes of a verdict (S7, S8).

## Step 4c — results (run after 1dd85e6d; nothing re-tuned)

Gate `scripts/mc_f14_lookahead_latency.py`, blob `aadc9abc4e55c1e5628046a48c68e89426d7bdc8`,
committed alone in 1dd85e6d after the pre-registration e8fe8ef3. Records:
`artifacts/mc_f14_lookahead_latency_fixed.json` (seeds 1411, 20261119),
`artifacts/mc_f14_lookahead_latency_fresh.json` (seed 9057),
`artifacts/mc_f14_lookahead_latency_plant.json` (seed 1411, `--plant-tail-only`).

**Invariants.** I2 blob pins GREEN on every run. I3 GREEN on every seed. I1: the storage plant
reads F1-a RED, 4,831 of 14,000 rebuilds wrong, as required. The fixed seeds and the fresh seed
AGREE on every criterion, so nothing is UNSTABLE.

| Criterion | Seed 1411 | Seed 20261119 | Fresh 9057 | Decides |
|---|---|---|---|---|
| F1-a: any rebuild differs | no, 0 of 14,000 | no, 0 of 14,000 | no, 0 of 14,000 | R-F14L-1 stands |
| F1-b: kept bytes above 25 KB per series-day | no, 1.06 KB | no, 1.17 KB | no, 1.10 KB | R-F14L-1 stands |
| L2: coverage below 0.85 | no, worst 0.971 | no, worst 0.970 | no, worst 0.970 | R-F14L-2 stands by its criterion (see below) |
| F3-a, p90 bound: a plant missed above 0.05 | FIRES, 0.765 | FIRES, 0.675 | FIRES, 0.71 | R-F14L-3 overturned |
| F3-b, p90 bound: a healthy cell refused above 0.05 | FIRES, 1.0 | FIRES, 1.0 | FIRES, 1.0 | R-F14L-3 overturned |
| F3-c, p90 bound: residual above 0.02 | FIRES, 0.030 | FIRES, 0.030 | FIRES, 0.031 | R-F14L-3 overturned |
| F3-a, max sighting | FIRES, 0.18 | FIRES, 0.225 | FIRES, 0.24 | the fallback statistic fails too |
| F3-b, max sighting | FIRES, 1.0 | FIRES, 1.0 | FIRES, 1.0 | the fallback statistic fails too |
| F3-c, max sighting | FIRES, 0.030 | FIRES, 0.030 | FIRES, 0.029 | the fallback statistic fails too |
| F4-a, `calendar_now` | FIRES, 0.025 false stale | FIRES, 0.026 | FIRES, 0.023 | that reading overturned |
| F4-a, `retrospective_vintage` | no, 0.001 | no, 0.0005 | no, 0.0005 | R-F14L-4 stands on this reading |

### What the results decide, by the pre-registration's own words

**R-F14L-3 is OVERTURNED under both statistics, so the ask becomes REPORT ONLY**, *"with the
residual stated and no pass or fail word"*. Why, from seed 1411's worlds:

- **Our own fetch gaps swamp the arrival.** A sighting is the first fetch at or after a bar's
  arrival. At two fetches a day the bound read from sightings refuses every healthy cell (next
  close and next open, on a FAST reader whose true tail is 3.75 h) in 0.995 to 1.0 of
  replications, at 35 days and at 120. At six a day and 35 days it still refuses next open on a
  FAST reader in 0.42. The bound measures how often WE look, not how late the vendor is.
- **Where it is tight enough to pass healthy cells it misses the tail.** Six fetches a day over 120
  days under the p90 bound refuses no healthy FAST cell, and misses the HEAVY plant (3 bars in 100
  arriving a day or more late) in 0.765 of replications, passing a cell whose true residual is
  0.030. A p90 statistic cannot see a 3% tail; the pre-registration built the world to test that.
- **Every other plant was caught in every world**: same close, close plus an hour on a slow
  reader, the declared aux row, and both UNMEASURED plants (an undeclared aux reader, an
  under-observed reader) each read flagged in 1.0 of replications.
- DRIFT (reported, not gated): coverage 0.998 to 1.0, because the bound was already far too wide.

**R-F14L-2 stands by the criterion it was given, and that criterion was too weak.** Coverage never
fell below 0.970. But coverage only asks whether the bound is high enough; the F3-b result shows
it is so high it is useless as a threshold. This is a limit of the pre-registration, recorded and
not repaired here: the log is a sound record of WHEN WE SAW a bar and a poor estimate of when it
ARRIVED. Its full stamp is still what `retrospective_vintage` needs (below).

**R-F14L-1 stands.** 0 rebuild mismatches in 14,000 on each seed across the located change kinds
(seed 1411: 670 corrected, 131 back-adjusted, 22 respanned, 3,304 extended, 9,873 same), at about
1.1 KB per series per day against a 25 KB budget. The plant that keeps only the newest year fails.

**R-F14L-4 stands on `retrospective_vintage` and not on `calendar_now`.** A calendar without a
holiday table calls a fresh bar stale on 2.3% to 2.6% of fresh sends (every post-holiday morning).
Reading staleness afterwards, from a later fetch that shows a newer bar already closed at the
send, was wrong on at most 0.1%. That reading needs R-F14L-2's full stamp, so the two go together.

### The asks, as they now stand (none ruled)

1. **R-F14L-1 (keep what a fetch replaces, daily and ohlcv files):** recommended. Forward only.
2. **R-F14L-2 (the vintage log keeps the newest bar's full stamp):** recommended as a RECORD, and
   as the input R-F14L-4 needs. NOT recommended as the arrival measurement for any threshold.
3. **R-F14L-3 (arrival invariant):** REPORT ONLY. Each judged cell's record names the reader its
   verdict assumes, its fill offset and that reader's measured arrival, with UNMEASURED said where
   it is unmeasured. No pass or fail word, no gate.
4. **R-F14L-4 (name a stale decision bar at the live daily send):** recommended on the
   retrospective reading only. No new latency gate.
5. **Rule 8, a per-strategy delay budget, and re-judging history on an imputed arrival:** not
   recommended (steps 1 and 3).

**A reopener, not built and not asked.** The stores' own "proven late" reading of step 1 (a fetch
made h hours after a close that did NOT hold the bar) bounds arrival from BELOW and is not inflated
by fetch gaps. It was not a pre-registered reading, so it is not scored here. An arrival bound for
a real gate would have to come from that, or from polls aimed at the close as `testing/bar_refresh`
and `runtime/publication_lag` already do, and would need its own four steps.

### The pre-adoption checklist (FIX_DRILL step 14)

- Reused holdout: none is read by any of this.
- Hindsight labels: the stale reading is retrospective by design and is used to NAME, never to decide.
- Small N per cell: Australia's curve rests on 653 fetches; the simulation's 35-day world shows what
  small N does (the p90 bound equals the maximum at 34 sightings).
- Uncounted trials: two statistics and two stale readings, all named before the run; nothing added.
- Cost differences: none charged or changed.
- A settled ruling re-opened: none. Rule 8 would re-open addendum 1129 and is not recommended.
- An existing module duplicated: none. `publication_lag`, `bar_refresh`, `execution_delay` and T2
  conditions (f) and (g) are reused or left as the gate.

### What this did NOT test

- No strategy's Sharpe and no verdict: step 1b found the invariant binds nowhere on today's stores.
- Fetch instants were uniform at random. The estate's real fetches cluster after closes, so the
  real log is probably less censored than the simulated one. That is a reason to measure it with
  the reopener above, not a reason to soften this result.
- Intraday storage, rule 8's experiment O-E, and CL-856's aux store beyond the two planted rows.
- CL-787, CL-811 and CL-858 are untouched; they are their own builds in this cluster.

**Agreement:**
- The stores (steps 1 and 1b), the full-text sources (step 2) and the simulation (step 4) AGREE
  that the vendor restates served bars and that keeping what a fetch replaces is cheap and exact
  on daily files (S1, S2, S6; 333 US series in 35 days; 0 mismatches in 14,000 rebuilds).
- They AGREE that no decision on today's stores is filled before its reader's bar could arrive,
  and that an arrival estimate is fragile: S5's *"sometimes too fast"* on the source side, and our
  fetch gaps on ours.
- They DISAGREE with step 3 on R-F14L-3. Step 3 took the shipped p90 bound over fetch sightings as
  a usable threshold. The simulation shows it refuses healthy cells at our fetch cadence and
  misses a 3% tail where it does not. That disagreement is settled by the pre-registered rule, not
  by re-tuning: REPORT ONLY.
- The sources DISAGREE with each other on whether a day of delay matters at daily frequency (S8
  against S9), and nothing here settles it.
