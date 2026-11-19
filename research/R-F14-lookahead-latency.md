# R-F14 lookahead and latency — the eight candidate rules, a four-step investigation

Session A11, worktree wt-A11, 2026-11-19. Cluster F14-VENDOR-FETCH-AND-TIME (rows CL-787, CL-811,
CL-856, CL-858). Sent out by Hussain's word in ledger note fe8a297e: *"the lookahead-and-latency
design research ... as a four-step investigation; no rule of it is ruled by this note."*

**Four-step: step 1 of 4**

Four steps, one commit each: (1) break every rule ALONE on our stores, (2) research at each break,
full text and graded, (3) refine and recommend, (4) pre-register, then simulate. **This commit is
step 1 only. It carries no recommendation.**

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
