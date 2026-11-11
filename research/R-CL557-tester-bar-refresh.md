# R-CL557 — the tester's own bar refresher (CL-557), and the F132 gate in both sealed lanes (CL-595)

Session A2, worktree wt-A2, 2026-11-11. Cluster F132-LOOP-SCHEDULER, its last two rows. Built under addendum 411's method.

## Gap (R3)

**CL-557.** What is missing: a refresher the tester owns. `market_data.get_daily` and `get_bars` return the cached file whenever it exists and `refresh` is False (`if path.exists() and not refresh:`, `adaptive_apex/data_vendors/market_data.py`), and the forward stage never passes `refresh` (`scripts/t1_paper_run.py`: `get_daily(dict(spec, source="eodhd"), fetched_on=args.fetched_on)`; `adaptive_apex/testing/asset_access.py` `resolve_access`; `scripts/t2_live_run.py` `_decision_bar` reads the same file). What the system does in its absence: a closed bar reaches T0, T1 and T2 only when the creation loop's sweep visits that instrument and refreshes it (`scripts/loop_background.py` `prepare_instrument`: `refresh = cached and cached[-1][0][:10] < today`), at whatever hour the sweep happens to reach it.

**CL-595.** What is missing: a way for `scripts/mc_f132_t2_reads_and_journal.py` to run inside one lane of the sealed suite. Its order world and oracle open the live cache `data/cache/BTC-USD_CC_daily.csv` (not tracked, so absent from the hermetic lane), and its J6 head arm runs `git show 87d58a96:scripts/t2_live_run.py` (the live lane's export carries no history, so `stdout` was empty and the head module compiled empty: `AttributeError: module 't2_head' has no attribute '_await_fill'`). The system's answer was to declare the 10 nodes live (`tests/live_state_tests.json`, by F118), where they still failed on every promotion.

What the mechanism does that the check does not require: the refresher asks on each leg's own venue clock and R-TB-4's own close, never on a wall-clock hour; a forming 24/7 row is not a held bar; every ask goes through the one vendor memory both loops share; every ask is a publication-lag sighting, so the lag CL-629's scheduler waits on gets measured as a by-product. For CL-595, the frozen head source is pinned and cross-checked against git wherever history exists, so the gate can no longer compile an empty module silently.

## Route (R4)

Claim (CL-557, the row's own words): *"The tester has no refresher of its own: `get_daily` returns the cached file whenever it exists and `refresh` is False, and T1 calls it without `refresh`"*. File and quote: `adaptive_apex/data_vendors/market_data.py` `get_daily`, *"if path.exists() and not refresh:"*; `scripts/t1_paper_run.py` line 217. Step 1 (our own cached data) answered: the vintage ledgers under `data/cache/vintages/` and the PR crew's cycle stamps in `data/health/activity_stamps.jsonl` measure it (section Measurement). Step 2 (the docstrings) confirms: `get_daily` calls itself "API-first, cache-through" and `loop_tester.py` names no refresh station. Steps 3 to 6 add nothing that explains the gap away; clause (b): the steps returned no explanation, so the claim survives.

Claim (CL-595): the row's measurement, AttributeError in the live lane at 328c4d59 and FileNotFoundError in the hermetic lane at 694423ee. Reproduced here: in wt-A2, which holds no `data/cache`, the gate's `oracle_bar` raised FileNotFoundError before the fix.

## Research, graded

| Grade | Source | Grade basis | Finding | Weight here |
|---|---|---|---|---|
| B | EODHD, *End-of-day historical data API* (eodhd.com/financial-apis/api-for-historical-data-and-volumes), read 2026-11-11 | the vendor, selling the data feed | *"We update each stock exchange 2-3 hours after the market closes."* *"Major US exchanges, NYSE and NASDAQ, are updated within 15 minutes after the market closes."* *"US mutual funds, PINK, OTCBB, and some indices update only the next morning."* 24/7: *"Treat the last row of a 24/7 series as a partial bar that is still being written, not a settled close."* | Shapes the gate's planted lag windows (widened four-fold) and the measurement's vendor window. Not decided on. |
| A | Cho & Garcia-Molina, *Effective page refresh policies for Web crawlers*, ACM TODS 28(4), 2003 (and SIGMOD 2000, *Synchronizing a database to improve freshness*) | peer-reviewed, replicated in the crawler literature | Under change times that are UNKNOWN (Poisson), uniform revisiting beats revisiting in proportion to change rate on average freshness, and neither is optimal. | The argument the other way: it is the case for a fixed TTL. Overturned here by its own assumption — our change times are KNOWN (a bar changes at its close), so the freshness-optimal act is to ask at the scheduled change, not at a uniform rate. Kept for the residue: the time between a close and publication is unknown, and inside it the policy is uniform (one ask per cycle). |
| A | Olston & Widom, *Best-effort cache synchronization with source cooperation*, SIGMOD 2002 | - | Source push beats cache-driven polling on divergence when the source cooperates. | No push exists for EODHD end-of-day data; the reconciled policy is cache-driven, timed by the known schedule. |
| B | Freqtrade, *Bot basics* (freqtrade.io), cited by `research/R-CL521-live-loop-cadence.md` | open-source practitioner, sells nothing directly (donations) | Candles fetched "only once per Candle to avoid unnecessary network traffic"; the loop's clock is not the bar's. | Shapes: one ask per leg per bar, keyed to the bar's close. |
| B | Brooker, *Exponential backoff and jitter* (2015) and Google SRE ch. 21, cited by `adaptive_apex/data_vendors/fetch_memory.py` | vendor engineering blogs (AWS, Google) | Retries amplify load; back off failures with jitter; cap re-asks. | Already the estate's rule; the refresher goes through `fetch_memory` rather than re-deriving it. |
| E | E — pre-registered here | - | Whether a per-cycle ask from each bar's close keeps every stepped leg current at a bounded vendor cost, against the creation loop's visits. | `scripts/mc_cl557_tester_bar_refresh.py`, section Simulation. |

## Reconciliation

The **code** runs a cache-through door that never refreshes for the tester, and one other refresher (the creation loop) that refreshes only what its sweep visits. The **vault** rules R-TB-4 (the forward stage consumes only bars its record declares complete; CL-482) and R-CL521-1 (bar modules due at bar close plus the measured publication lag; the cutover is F153's) and states that the tester's freshness is not the scheduler's to wait for. The **research** says: ask at the known change time, push where possible, back off failures.

Where they disagree, and why:

1. **R-CL521's cost section** says vendor calls are unchanged by the scheduler — an assumption, made before anyone measured that a bar module would read a series nobody refreshed (a stale document, CL-557's own row says so). The refresher is the fetch it assumed away.
2. **Two owners of the FX daily close disagree** (R4 clause (a): the contradiction is the finding). The session clock (`intraday_session.SessionClock`, which `bar_scheduler` uses) ends the FX day at 17:00 New York, 21:00 UTC; R-TB-4's record closes the daily bar at 00:00 UTC (`session_calendar` "fx" `daily_bar_close`, provisional R-F14-1, *"the latest candidate is the one that never trusts an open bar"*). Timed by the session clock alone, the refresher asked up to three times for a bar nothing would hold — the gate's second run found it (FX asks fell from 3.1 to 1.0 a day once timed by the later close). The refresher now times a daily bar by the LATER of the two, both read from their owners. The scheduler's own FX due time still uses the session clock alone; that is logged through the fault door as CL-654 (K05, cluster F153-BROKER-BAR-CUTOVER) and is F153's, not this fold's.
3. **R-TB-4 withholds the final bar of every venue with no calendar** (basis UNDETERMINED: `.KO`, `.SW`, `.PA`, `.AS` among the tester's legs; CL-182, folded into the OPEN row L04). The day rule therefore reads the cache's newest ROW, as the creation loop's rule does, and not the trusted prefix; read on the trusted prefix it asked every cycle forever (the gate's first run).

## Measurement

Measured on this tree's stores, 2026-11-11 (script kept in the session scratchpad, `measure_stale_steps.py`): 674 tester cycles since 2026-10-15, each cycle's start from the PR crew's stamp (`data/health/activity_stamps.jsonl`), each leg's newest closed bar at that instant from its vintage ledger (`data/cache/vintages/<stem>_daily.jsonl`, `observed_at` and `last`, a row counted closed only where its close preceded the fetch). A leg-cycle is STALE when the vendor's stated window had passed for a newer bar (US 15 min, other session venues 3 h, 24/7 1 h a priori).

| class | leg-cycles | stale | median h past the window | p90 h | stale with +3 h margin |
|---|---|---|---|---|---|
| equity | 22,873 | 16.9% | 4.01 | 11.43 | 10.2% |
| crypto | 608 | 17.6% | 2.82 | 8.14 | 8.6% |
| fx | 1,808 | 27.8% | 5.66 | 12.41 | 19.9% |

Basis: derived from data (the stores named); the vendor windows are B and the margin arm shows the result does not rest on them. Venues with no clock (the five legs above) are excluded from this table, since their close is not known here.

Direct observation, read-only, 13:28 UTC 2026-11-11: the vendor already served the 2026-11-11 bar for 005930.KO, 009150.KO and 1308.HK (sessions closed 06:30 and 08:00 UTC), and the cache did not hold it. A live reading at 13:37 UTC with the shipped `reading`: of 45 legs, 33 held, 7 DUE (1308.HK, BHP.AU, PME.AU closed today; STN.TO, TIH.TO, TT.US, WM.US still without 2026-11-10's close, sixteen hours on), 5 with no venue clock.

## Simulation

`scripts/mc_cl557_tester_bar_refresh.py` runs the SHIPPED `refresh_due` and `reading` on planted vendor worlds (five legs, one per clock, lags from the vendor's windows widened four-fold, late bars 0-10%, an hourly cycle with 10 minutes' jitter, 14 days, the 3% of asks the vendor memory defers) against the arrangement before CL-557 (the creation loop's visits, Poisson, mean gap 4-16 h; both policies keep those visits, as live does). Fixed seeds 20261111 and 20261112 (24 worlds) and a fresh seed 77001 (12 worlds).

| run | worlds | invariants | stale share, venue-clock legs (refresher / baseline, medians over worlds) | hours past publication of a stale step, median / p90 (refresher; baseline) | worlds better | sign p |
|---|---|---|---|---|---|---|
| fixed 20261111, 20261112 | 24 | I1-I7 GREEN | 0.1% / 27.6% | 0.56 / 0.95; 6.96 / 27.0 | 24 of 24 | 6e-08 |
| fresh 77001 | 12 | I1-I7 GREEN | 0.1% / 26.7% | 0.50 / 0.83; 6.80 / 24.1 | 12 of 12 | 2.4e-04 |

Vendor cost (I7, fixed seeds), asks per leg per day, median (max): crypto 3.6 (5.4), fx 2.6 (4.6), US 0.9 (3.8), other session 5.4 (7.7), clockless 22.4 (22.9); the bound is 24. On today's 45 legs that is about 200 asks a day, 0.2% of the plan's 100,000. The records are under `artifacts/cl557_tester_bar_refresh/`, dated 2026-11-11.

Plants, each on the same path, each turning its clause RED: `forming-bar` (every row read as held) I1 RED, 458 violations on 4 worlds; `never-ask` I1 RED, 1,317 violations, and I6 RED (no world better); `ask-always` I2 RED, 4,574 needless asks; `ignore-memory` I5 RED, 63 asks the memory deferred.

**Three amendments, each found by running, each recorded in the gate before acceptance:** (1) the first run read the day rule on the trusted prefix and asked a clockless leg every cycle forever — the module was wrong, fixed to the creation loop's own rule on the newest row; (2) the second run timed FX by the session clock and asked for bars R-TB-4 would not hold — the module was wrong, fixed to the later close; the oracle's own close was wrong in the same way and now reads the ruled owner directly; (3) the `forming-bar` plant read I1 GREEN because the oracle compared labels, not values — a forming row carries the right date and the wrong value, which is what T1 would consume; the oracle now checks the held value is final. No invariant, threshold or criterion moved; I1 was narrowed, before acceptance, to venue-clock legs because a clockless venue's final bar is withheld by R-TB-4 whatever the refresher does, and that staleness is reported separately.

**Does it miss a scenario the research covered?** The research's cases are: change at a known time (covered, every leg); change at an unknown time after a known one (the publication lag; covered, drawn per bar, with late bars); a source that cannot be pushed (covered, the design); retries under failure and throttle (covered by `fetch_memory`, whose deferral the gate plants). Not covered: a vendor that publishes a bar and then RESTATES it — that is F29 and F16's reading (`holder_restatement`), which runs every cycle on whatever the refresher fetched, so more refreshes mean restatements are seen sooner, not missed.

Agreement: the code, the vault and the runs agree that the forward stage must fetch its own closed bars and must never hold a forming one; the measurement and the simulation agree on the size (a sixth to a quarter of steps stale, hours past publication, against a fraction of a percent). They disagree on one thing this build does not settle: which clock owns the FX daily close for the scheduler — the refresher follows R-TB-4's, and the scheduler's is logged.

## Differential

Candidate gaps, and the evidence that separates them:
1. **The vendor is slow** (the delay is publication, not ours). Refuted for most legs: the vendor states minutes to three hours, and the direct read at 13:28 UTC found bars five to seven hours old at the vendor and absent here.
2. **The creation loop's refresh is broken** (it should refresh and does not). Refuted: it does what its rule says — it refreshes what it visits; its visit gaps are the measured first-sight gaps (median 6 to 12 hours, CL-557's row).
3. **The tester has no refresher** (the row's claim). Confirmed: no tester code passes `refresh`; the gate shows that adding one removes the staleness the measurement found.
4. For CL-595: **the gate's inputs are outside its commit** versus **the lanes are wrong**. The lanes do what they are ruled to do (F106, F118); the gate needs both history and live data, which no lane has by design. The gate is changed, not the lanes.

## Classification

Not a money path, not a venue order, not the universe or compliance, no §51 or §46.3 amendment, no append-only rewrite. An external send: the refresher asks EODHD, as the creation loop already does, under the existing flat plan (no marginal spend; 100,000 calls a day, `adaptive_apex/data_vendors/aux_feeds.py`), through the same vendor memory. No new number enters a decision path: the ask is orchestration (when to ask the vendor), never a decision input, and every step still consumes the bars its record declares. **No ruling is needed; no provisional is taken.**

## Pre-mortem

Assume this failed in a month. Why? (a) The vendor throttled the account because the tester asked every hour for five clockless legs: bounded by the gate's measured cost (about 22 asks a day per clockless leg, about 200 a day across today's 45 legs, 0.2% of the quota) and by `fetch_memory`'s throttle pause. (b) A refresh rewrote a file mid-read and T1 read a torn pair: the publish is pair-locked and kill-safe (F98, CL-351), the same path the creation loop uses. (c) A holiday the clock does not know made a session leg DUE all day: one ask a cycle, recorded NOT_YET, bounded. (d) The refresher's extra publishes swamped the vintage ledgers: one row per ask, a few hundred a day, recorded. (e) It refreshed a leg the step does not read (a different spec, another field): `targets` builds each spec as T1 does and a test pins it.

## Break test before adopting

- **Reused holdout / hindsight labels:** none. The gate reads planted worlds only; the measurement reads stored history and grades no strategy.
- **Small N per cell:** 674 cycles and 25,289 leg-cycles in the measurement; 24 + 12 worlds in the gate, each 1,680 steps; the sign test reads the between-world spread.
- **Uncounted trials:** three amendments, each recorded in the gate and above.
- **Cost differences:** none to returns; the vendor-call cost is measured and stated.
- **A settled ruling it re-opens:** none. R-TB-4 is honoured (it decides held); R-CL521-1's scheduler and its cutover stay F153's; addendum 768's UNDETERMINED fallback is not touched (the day rule reads around it, as the creation loop does).
- **An existing module it duplicates:** checked with `tools/capability_inventory.py --check refresh` (38 modules). It reuses `SessionClock`, `bar_scheduler.bar_closes`, `bar_completeness.session_close_utc`, `trusted_series.trusted_reading`, `fetch_memory`, `routing.refusal_key`, the data door and `publication_lag`. It adds the one thing none of them does: ask for the tester's legs at their closes.

## CL-595: the fix

The gate's two outside inputs are frozen beside it under `scripts/fixtures/mc_f132/`: the live cache's BTC-USD.CC rows 2026-10-20 to 2026-11-06 as they stood on 2026-11-11, and `scripts/t2_live_run.py` at 87d58a96 byte for byte, pinned by sha256 of its text with line endings normalised (`core.autocrlf` is true here). Inside the order world `t2.REPO` points at a temporary root holding the slice, so the shipped `_decision_bar` reads it; `LIVE_ORDERS` is the only other REPO path the held order path reaches, and it was already redirected. The 10 nodes leave `tests/live_state_tests.json` (shrink-only, and they are now hermetic). Tests: the plant runs the world with no repository cache and git refused; the twin checks the frozen copy against git where history exists; a third refuses a drifted copy. Both lanes: 45 passed in wt-A2, which holds no `data/cache`.

## Limits, stated

- The five clockless legs pay the day rule's cost (asks before the venue's close and through the weekend) until their venues have calendars: CL-182, folded into the OPEN register row L04.
- The refresher assumes no publication lag; it asks from the close each cycle. Starting at the measured median lag (`lag_summaries`) would cut empty asks; it is not wired, because R-CL521-1 (ii)'s use of that lag belongs to the scheduler (F153), and the sightings start accruing now.
- A NOT_YET ask republishes the same bytes; the vintage ledger records it as SAME.
- The FX close disagreement between the session clock and R-TB-4 remains in `bar_scheduler`: CL-654, F153's.
