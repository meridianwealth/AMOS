# CL-1374: a vendor outage that freezes the T1 paper book's caches raises nothing

Cluster F14-VENDOR-FETCH-AND-TIME, hand #16, engineering row (no ruling). Session A10, worktree wt-A10,
2026-12-11.

## Route (R4, with file and quote)

The claim (vault `05-build/open-items.md`, CL-1374): *"HC.freshness grades every series against its OWN last
fetch day (`scan` is called with no `as_of`), so a cache last fetched 20 days ago reads fresh ... the
tester's refresher writes each failed ask as `FAILED` to `data/tester/bar_refresh.jsonl`, which nothing
reads."*
- **Step 2, the docstrings.** `adaptive_apex/health/freshness_wire.py` `freshness_receipt` calls
  `fr.scan(cache_dir, not_series=passed_over)` with no `as_of`. `adaptive_apex/data_vendors/freshness.py`
  `assess` reads `query_day = fetched if as_of is None else _date(as_of)`.
- **Step 4, who consumes.** The nightly receipt, at component 50. The one run-day caller is
  `alerts/rules.py` `stale_traded_series`, which covers the traded universe only (CL-531).
- **Step 5, the store.** `data/tester/bar_refresh.jsonl` records each ask, and no health, alert or script
  reader exists (the row's census).

## Differential

- **K1, grade the whole cache at the run day** (the row's first cure). This predicts a flood. Measured
  on the live cache, 2026-12-11, read-only: `freshness.scan('data/cache', as_of='2026-12-11')` flags
  1,393 of 3,705 sidecars. Most are series no loop steps on. That is the reason CL-531 kept the run-day
  grade inside one alert. Rejected.
- **K2, grade the paper book's OWN files at the run day.** These are the files `bar_refresh.targets`
  lists, at `market_data.cache_path`, the same list the refresher asks for. This predicts a handful.
  Measured, same day: 46 targets, 1 stale. **ISUS.LSE's daily file was last fetched 2026-12-08 and is 4
  bars behind; BH-ISUS-001 last stepped 2026-12-07.** The refresher record holds no ISUS row at all. That
  is a real, live case of exactly this gap, logged as CL-1450.

## Gap

What is missing: a run-day reading of the series the paper book steps on, and a reader of the refresher's
FAILED asks. What the system does today: the receipt reads GREEN while a leg's cache is frozen, and failed
asks go unread.

## Classification

Health check. No money, venue order, universe or compliance act. No amendment, rewrite or external send.
No new number: the staleness tolerance is `freshness.Freshness.stale`'s own one session, and the calendar
is the venue's. Not parked.

## Pre-mortem

Assume this failed within a month. The likely causes:
1. The registry lists a leg whose file is legitimately absent. It is reported as "no sidecar", stale by
   name. That is deliberate: an absent file is not a fresh one.
2. A FAILED burst on a vendor blip ambers one night. That is the design: the receipt names the asks, and
   the next night clears them.
3. The registry read raises. The reading returns nothing, and the existing scan still stands. That fails
   open to the old behaviour, and is stated.

## Own measurement (derived from data, live tree, read-only, 2026-12-11)

`paper_book_reading` run on the live root for the run days 2026-12-09, 10 and 11: 46 targets, 1 stale
each day (ISUS.LSE 2, 3 and 4 bars behind), and 0 FAILED asks. The refresher record holds 0 FAILED rows in
total (row evidence: 2,550 asks), so the FAILED arm is LATENT.

## Graded sources (added 2026-12-14 before the note's first commit; carried from `research/R-CL787-vendor-slo-counting.md`, rows 4 and 5, which fetched and graded them, and not re-fetched here)

| Grade | Source (what it sells) | Quote | What it bears on here |
|---|---|---|---|
| B | Google, *Site Reliability Engineering* ch. 4, and *The Site Reliability Workbook* ch. 2 (Google sells Google Cloud; O'Reilly sells the book) | *"not measuring behavior at the client can miss a range of problems that affect users"* | grade freshness where the series is CONSUMED (the paper book's own files, at the day it steps) and not at the fetcher's own last day, which is the server-side view the row found blind |
| B | Google, *The Site Reliability Workbook* ch. 5, alerting on SLOs (same) | its downside of pooling: *"a complete failure of an individual service may not count as a significant event"* | a whole-cache grade (K1, 1,393 of 3,705 flagged) buries one frozen paper-book file; grading the book's 46 targets apart makes ISUS.LSE's one stale file a named event |
| B | **Contrary.** The same chapter | *"Combine smaller services into a larger service for monitoring purposes."* | argues for the pooled grade; answered by scope, not dismissed: the pooled scan of the rest of the cache still grades each file at its own fetch day (the `fr.scan` call is unchanged), and only the paper book's own targets are graded apart |

Decided on the B rows plus our own measurement; no A source exists for cache-freshness grading.

## Reconciliation

The code grades at the fetch day. The vault's CL-531 chose the run day for the traded universe only, as an
engineering call. The research the row cites (the dossier's X08, FP24 and V2/V3 contract) says "No data =
UNKNOWN, not green". These agree on the rule and differ on reach. K1 shows why a whole-cache reach
floods, so the build reaches exactly the paper book.

**Simulation leg (planted run):** tests/test_cl1374_paper_book_freshness.py

No figure moves, so there is no Monte Carlo. The planted run is 2 plants, red on HEAD 5b5472bd (a series
frozen 20 days, and a FAILED ask on the run day, both read GREEN), and 3 twins: fresh reads green, an old
FAILED ask is not today's, and a stale series outside the book does not turn the receipt.

**Agreement:** the code reading, the live measurement and the planted run agree that a frozen paper-book
series read GREEN, and the live tree has one now (ISUS.LSE). They disagree with the row's first cure
(whole-cache run-day grading), which the measurement shows would flood. The build follows the
measurement.
