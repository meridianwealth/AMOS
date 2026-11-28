# R-CL967 — the FX candle store has a builder and no runner

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-967 (K16,
logged from CL-962's step 1). The row needs no ruling, but its fix chooses how a fetch is
scheduled, which this estate has treated as a reviewable choice before (R-CL858-1), so the four
steps are run and the choice is brought, not assumed.

## Step 1 — route, and each option broken alone on our stores

**The claim** (CL-967): *"nothing runs `scripts/build_fx_candles.py`, so the one-clock candles
L77 built stop at 2026-10-16 and every reader of `series/fx_candle` reads a month-old series
without being told."* FILE `adaptive_apex/series/fx_candle.py`, `read(symbol, cache=None, *,
include_holes=False)`: it returns the store's candles and nothing about their age.

**Measured 2026-11-20, read only, on the live tree.** The store holds 8 pairs (CHFSGD, CHFZAR,
EURUSD, MXNZAR, USDCHF, USDMXN, USDSGD, USDZAR), each ending 2026-10-16, against 157 vendor FX
daily files. So the store is not "the FX candles"; it is eight pairs built once. The runner's own
design (`data_vendors/fx_minute_budget.py`): incremental from the store, capped at 300 requests a
run, its own fetch memory, one request per 120-day window, about 3.7 s a request. So catching the
8 pairs up is about 8 requests, and keeping them current is 8 a day; building all 157 from 2010 is
about 43 windows a pair, several thousand requests, which is what the cap exists for.

**Who reads the store** (step 4 of R4): no standing loop imports `series/fx_candle`. CL-962
(A2) recommends it as the FX basket's calendar, so its first reader is not yet built.

The options:

- **(a) A new standing loop** in `scripts/daemon_manager.py` LOOPS running the builder daily, as
  `venue_fees` runs daily and `cost_sensitivity` weekly. **Break a-1:** a new daemon is a
  deployment change to every release, its own log, liveness and census, for 8 requests a day.
  **Break a-2:** it would fetch for 8 pairs nobody yet reads.
- **(b) An aux feed** at the creation loop's sweep start, as the breadth cache's producer
  (R-CL858-1, still provisional and under review). **Break b-1:** it puts a second loop-edge
  publisher fetch in the creation loop while the first is still before Hussain. **Break b-2:**
  the same 8-pair scope as (a).
- **(c) A Windows scheduled task.** **Break c-1:** a new scheduled task is Hussain's act, as every
  task cutover has been.
- **(d) Say the age at the reader.** `fx_candle.read` reports how old the newest candle is, so a
  reader is told instead of silently reading a month-old series; no fetch is scheduled.
  **Break d-1:** it does not make the store current; it only stops the silence.

## What step 1 leaves standing

The row names two defects: nothing runs the builder, and the reader is not told. (d) closes the
second on its own and needs no new fetch, no new daemon and nobody's act. (a), (b) and (c) close
the first, and each is a scheduling choice for a store with eight pairs and no reader yet;
CL-962's own build is where a reader arrives, and the cadence it needs is that build's input.
Steps 2 to 4 follow.

## Step 2 — the sources, read at each break

Read 2026-11-20 by a research leg. NOT USED: ISO/IEC 25012 (HTTP 403), the DAMA DMBOK (not
opened), Chengalur-Smith, Ballou and Pazer 1999 (not opened). Row 4 was read at its abstract only
and is marked so.

| Grade | # | Source (and what its publisher sells) | What it says | Bears on |
|---|---|---|---|---|
| A | 1 | Wang and Strong, "Beyond Accuracy: What Data Quality Means to Data Consumers", J. Management Information Systems 12(4), 1996, MIT full text (peer-reviewed; replication not checked in this run) | *"TIMELINESS: The extent to which the age of the data is appropriate for the task at hand."* and *"ultimately it is the consumer who will judge whether or not a product is fit for use"* | (d): the age is the consumer's to judge, so the reader must be told it |
| B | 2 | Google, The Site Reliability Workbook, "Data Processing Pipelines", sre.google/workbook/data-processing. Google sells cloud | *"The oldest data is no older than Y."* and *"Stale data is almost always better than incorrect data."* | a freshness bound needs a running pipeline to meet it: (a), (b), (c) |
| B | 3 | Google, The Site Reliability Workbook, "Implementing SLOs". Google sells cloud | *"Make all clients of the league table check the watermark when they request fresh data"* | (d): the watermark is read on every request |
| C | 4 | **Contrary.** Fisher, Chengalur-Smith and Ballou, Information Systems Research 14(2), 2003, ABSTRACT only, so NOT USED for a decision | *"Doing so would be worthwhile only if DQI is used and affects the decision made."* | a stated age helps only if a reader acts on it: (d) alone may go unread |

### Step 2, what the sources do to step 1's breaks

- **(d) is what the consumer-side literature asks for** (rows 1 and 3): tell the reader the age
  and let the reader judge it for its task.
- **Break d-1 stands and is sharpened by row 4:** a label nobody reads changes nothing. So (d)
  must hand the age to the reader in the value it reads, not in a log line.
- **(a), (b), (c) need an owner and a bound** (row 2), and the bound is the reader's need, which
  does not exist yet: the store's first reader is CL-962's unbuilt build.

## Step 3 — the recommendation

**Build (d) now, as engineering, and leave the schedule to the store's first reader.**

1. **(d), refined by row 4's contrary reading.** `series/fx_candle.read` keeps returning a list of
   candles, so no caller changes, but the list it returns carries the store's newest candle day
   and the file it was read from as attributes (`newest`, `source`). A reader that compares the
   newest day with its own decision day is told the age in the value it reads, never in a log
   line. No clock is read: the reader brings its own day, as every reader in this estate does.
2. **No schedule is built now.** A daemon (a), a sweep-start feed (b) or a scheduled task (c) would
   fetch for eight pairs that nothing reads. The bound a schedule must meet is its reader's (row
   2), and the store's first reader is CL-962's unbuilt FX basket calendar. That build names the
   cadence it needs and takes the runner with it; this row carries the gap to it as a LEFTOVER.
   Choosing (c) would also be Hussain's act, so no ask is raised for a store nobody reads.

**What the build does that the row's check does not require:** it states the age where it is
read, so a reader written later cannot be silently a month stale; and it names, in the code, the
runner that would refresh the store.

**Step 4** is a planted run, not a Monte Carlo: no figure, threshold or policy moves. Stores of a
known newest day are written through the shipped writer, and the reader must report that day
exactly; the plant is today's reader, which reports nothing.

## Step 4 — the planted run, and the build

No figure, threshold or policy moves, so step 4 is a planted run, not a Monte Carlo (stated in
step 3). Built: `series/fx_candle.CandleList`; `read` returns it, carrying `newest` (the store's
newest COMPLETE candle day) and `source` (the file read). The candles themselves are unchanged and
it is still a list, so no caller changes.

**Simulation leg (planted run):** tests/test_cl967_candle_age.py

Results: 2 collected, 2 passed; on HEAD both failed (the plant: a store ending 2026-10-16 says
nothing; the twin: an empty store has no `newest`). Focused: 43 collected, 43 passed.

**Agreement:** the code (a reader with no age), the vault (the row: *"without being told"*) and
the sources (Wang and Strong: the age is the consumer's to judge; Google: a watermark read on
every request) agree that the reader must be told. They DISAGREE on the schedule: the row reads
it as a defect today, while the sources tie a freshness bound to a reader's need, and the store
has no reader yet; the schedule is carried to CL-962's build.
