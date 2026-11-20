# R-CL967 — the FX candle store has a builder and no runner

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-967 (K16,
logged from CL-962's step 1). The row needs no ruling, but its fix chooses how a fetch is
scheduled, which this estate has treated as a reviewable choice before (R-CL858-1), so the four
steps are run and the choice is brought, not assumed.

**Four-step: step 1 of 4**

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
