# R-F131 — the bar scheduler of R-CL521-1: when a bar is DUE, what the delay bound is made of, and why the feed decides more than the clock

Session adaptive-apex-oneclick-prod-a1, cluster F131-INTRADAY-HORIZON, row CL-521's scheduler half; 2026-11-10.
Written BEFORE the code. Sections 1 to 5 were fixed before the gate's first run; section 6 records what running it showed.

## 1. The question

Hussain's goal, through amos-assistant: a 15-minute rule on IBKR is still scored about 75 minutes after its decision (`fill_convention.DELAY_BOUNDS["ibkr"]` = 3,660 s, the tester's hourly poll plus 60 s), which he called *"too much for swing and intraday"*. R-CL521-1 (addendum 1063) ruled HOW the delay falls: one scheduler, bar modules due at each held strategy's bar close **plus the measured publication lag of its data source**, every tick's drift recorded, and the bound **re-derived from that measured drift plus the venue's accept-to-fill** (clause (v)).

What it is not: the order module's live sending (clauses (iii), (vi), (vii)), which needs live mode and Hussain's F109 acts; and the choice of source, which section 3 shows is reserved.

## 2. The three sources, reconciled

| Source | What it says | Where it is |
|---|---|---|
| CODE | The live path runs once per tester cycle; `--interval-seconds 3600`. The bound is a constant, `DELAY_BOUNDS`, dated 2026-11-03. Nothing measures a source's publication lag or a tick's drift. `execution_delay.quantile_upper_bound` already gives distribution-free order-statistic bounds | `scripts/daemon_manager.py` tester; `adaptive_apex/research/fill_convention.py` lines 904-914; `adaptive_apex/runtime/execution_delay.py` lines 145-185 |
| VAULT / LEDGER | Ruled: due = bar close + MEASURED lag, never a wall-clock hour (1063 (ii)); bound re-derived from drift (1063 (v)); per-bar writes BUILT (1084); account_sync minimum gap BUILT (1087); the choice of which series the loops read stays OPEN and Hussain's (818) | addenda 1063, 1084, 1087, 818 |
| RESEARCH / MEASUREMENT | prod-8a's 24-hour probe (`C:/t/br/lag_probe.jsonl`, 10 rounds 2026-11-04 19:10 to 11-05 13:12 UTC): the newest EODHD 1m bar was 312 to 1,692 min old and jumped DOWN once a day (FX and BTC at about 05:00 UTC, US names at about 07:00), so EODHD intraday is a once-a-day BATCH; Kraken and Binance public candles were 0.4 min old at every round. Read on 2026-11-06, EODHD's real-time door was 51 s old (addendum 1085's FX paragraph) | the probe file; ledger line 96042 |

**The disagreement, and why.** The code's bound says the delay is the POLL (3,600 s). The measurement says the data the poll reads arrives HOURS after the bar closes, so on any EODHD-fed decision the real delay from close to decision is the publication lag, which the declared bound leaves out. The bound's own basis names only the poll and accept-to-fill. R4 clause (c): a declared basis explains what was measured, never the value of what was not. **So the constant is optimistic for EODHD-fed sub-day decisions, and a scheduler alone cannot fix it**: firing at close + lag on an EODHD source fires 5 to 29 hours late, which is worse than the stated 61 minutes and the same as what actually happens today. The 75 minutes falls only when the bar source is one whose lag is minutes: the venue's own bars (Kraken public OHLC, IBKR's bars) or EODHD's real-time door. Which source the loops read is the reserved question of 818 and is put to Hussain (section 7), never settled here.

**What the reconciled picture decides.** Build the scheduler so the SOURCE is data: each source's lag is a measured quantity with a distribution-free bound, the due time reads it, and the bound is derived from what is measured. With the source unruled, the scheduler's arithmetic is right for every source, and its honest output on today's EODHD feed is "the bound is hours", which is the finding.

## 3. Graded findings

Grades as Hussain set them: **A** peer-reviewed and replicated; **B** practitioner-measured, self-published by someone selling something (named); **C** marketing or anecdote; **D** our own measurement; **E** worth pre-registering as an experiment.

1. **A — Perold (1988), "The Implementation Shortfall: Paper vs. Reality", JPM 14(3).** The cost of delay is the price move between decision and fill; it is the right yardstick for "how late is too late". Already the ground of R-CL521-2.
2. **A — Almgren and Chriss (2001), "Optimal execution of portfolio transactions", Journal of Risk 3(2).** Timing risk of an unexecuted position grows with sigma times the square root of the time it waits, so the cost of an hour against a minute is about sqrt(60), roughly 7.7 times, at the same volatility. This is why a minutes-scale source matters and seconds of drift do not.
3. **A — Hasbrouck and Saar (2013), "Low-latency trading", Journal of Financial Markets 16(4), 646-679.** Latency at the millisecond scale is the HFT's game; their measure concerns sub-second reaction. Bounds the scope: R-CL521-1 (ix) already says nothing sub-second.
4. **A, arguing the other way — Baron, Brogaard, Hagströmer and Kirilenko (2019), "Risk and return in high-frequency trading", JFQA 54(3), 993-1024.** RELATIVE latency explains large gaps in trading performance, even between fast firms. Read against our case: it argues that being slower than competitors costs money on short-lived information. It does not overturn the design: its channel is information that decays in milliseconds to seconds, which a bar-close strategy at 15 minutes never trades on; but it is a warning that a 15m rule whose edge sits in the first minutes after the close (the adverse-first-hour shape of R-CL523) is in a race the estate cannot win, which the judge's measured bound already prices.
5. **A — Varghese and Lauck (1987), "Hashed and hierarchical timing wheels", SOSP '87, 25-38.** A timer facility with many outstanding timers wants O(1) start and stop; for a few hundred holders a sorted next-due computation is enough, and the timing-wheel result is the citation if holder counts grow by orders of magnitude.
6. **B — EODHD's own page (a data vendor, selling the data):** intraday is *"delayed and finalized about 2-3 hours after the market close"*. **Contradicted by D**: the probe saw a once-daily batch, 5 to 29 h lag.
7. **B — Kraken API docs (the venue, selling trading):** the public OHLC endpoint returns the in-progress candle as its last entry. Agrees with CL-83's finding for Binance; a closed-bar reader must drop the last entry.
8. **D — prod-8a's probe (section 2).** Ten snapshots, ages only. It measures the AGE of the newest bar, which bounds the lag from below at that instant; it is NOT a sample of per-bar publication lag. N is small and the snapshots are two hours apart.
9. **C — "polling every minute is good enough"** (common forum advice): not leaned on.
10. **E — pre-registered here (section 5):** whether a bar-close scheduler with a measured-lag bound and a bounded retry beats an hourly poll on decision delay, never consumes an unpublished bar, keeps daily holders' firings unchanged, and yields a bound that covers the true delay.

Decided on A: delay cost scales with the square root of the wait (2), so the reduction worth building is hours to minutes, not minutes to seconds (3), and a scheduler is the mechanism (5). Shaped by B: the closed-bar rule (7). Not leaned on: C.

## 4. The proposal

`adaptive_apex/runtime/publication_lag.py` — the lag of a CLOSED bar at a source is `first_seen_at − bar_close`, observed by polling the source and recording the first poll at which each closed bar appears; summarised per source by `execution_delay`'s distribution-free 95% upper bound on the p90, with `n` and the poll interval (the observation's resolution is added to the bound, because a bar first seen at poll k appeared at most one poll interval earlier). Too few observations reads UNMEASURED, never zero.

`adaptive_apex/runtime/bar_scheduler.py`, pure, no wall clock:
- `bar_closes(symbol, interval, start, end)` — the close instants of a holder's bars on its venue's clock (`intraday_session.SessionClock`; a session venue's last bar capped at the session close; crypto on the UTC grid; FX inside its 17:00 New York week; a daily holder at its day's close).
- `next_firing(holder, after, lag_upper_s)` — the first bar close c with c + lag > after; due = c + lag_upper. An UNMEASURED source has no due time: the holder stays on the declared poll and says so.
- `due(holders, now, last_bar)` — one firing per holder for its NEWEST closed bar not yet consumed; missed bars collapse into that one firing and are counted, never replayed one by one (a decision on a stale bar is a decision live would not make).
- `retry_after(firing, now, attempt)` — when the bar is not yet published at its due time, re-ask after a bounded backoff; never consume the newest row as closed until the source shows it.
- `TickRecord` (module, scheduled, started, ended) and `drift_bound(ticks)` — the 95% upper bound on the p90 of started − scheduled.
- `derived_bound(lag, drift, accept_to_fill)` — R-CL521-1 (v): their sum, each with its basis; any missing part reads None with the part named, and the declared `DELAY_BOUNDS` stand.

**What the mechanism does that the check does not require (R3):** the retry that refuses an unpublished bar; the collapse of missed bars to one firing; the bound that names which part is unmeasured; and the lag reader that adds the poll's resolution rather than reporting the first-seen difference raw.

**What is NOT built here, and why.** Replacing the tester's hourly cycle with the scheduler's process (registering it in `daemon_manager.LOOPS` and moving the bar modules off the tester) would create a second runner unless done as one cutover, and it changes nothing while the source is EODHD intraday. It is the step after the source ruling. The order module's live sending waits on live mode (F109).

## 5. The gate, pre-registered (`scripts/mc_f131_bar_scheduler.py`)

Worlds: 30 holders a world drawn over {BTC-USD.CC, EURUSD.FOREX, SPY.US} × {15m, 1h, 4h, 1d}; ten trading days from 2026-10-12; each source a planted lag distribution (lognormal, median drawn in [20 s, 300 s], sigma 0.6) and each module a planted start drift (exponential, mean drawn in [0.2 s, 5 s]); the hourly poll at a uniform random phase as the incumbent. Seeds 131, 521, 1063 and fresh seed 20261110, 6 worlds a seed.

Invariants, each GREEN on every world:
- **I1 never early**: no firing consumes a bar before its planted publication instant (the retry catches every early due).
- **I2 faster**: on every world, for 15m and 1h holders, the scheduler's p90 close-to-decision delay is at most the hourly poll's p90 and at most the planted lag p99 + drift p99 + one backoff.
- **I3 daily untouched**: removing every sub-day holder leaves each daily holder's firing instants identical (R-CL521-1 (ii)).
- **I4 recorded**: every firing carries scheduled, started and ended.
- **I5 bound honest**: the derived bound covers the planted world's true p90 close-to-decision delay on at least 95% of (world, venue) pairs, and is strictly below `DELAY_BOUNDS` for every venue where the planted lag p90 is under 600 s.
- **I6 session respected**: no firing for a SPY bar closing outside its session; one firing per holder per collapsed gap.
- **I7 unmeasured is not zero**: a source with fewer observations than a bound needs yields no due time and no derived bound.

Plants, each must read RED on its invariant at one world: `early` (due at the close, lag ignored) → I1; `wallclock` (fire on the hour) → I2; `couple` (daily holders fire on sub-day firings) → I3; `norecord` → I4; `rawlag` (the lag reader drops the poll resolution) → I5; `nocap` (no session cap) → I6; `zerolag` (unmeasured read as 0) → I7; `replay` (missed bars fired one by one) → I6.

Materiality: I2's comparison is per world on the p90 of at least 100 firings; I5's 95% coverage is checked against the binomial: with 18 or more (world, venue) pairs, a cover rate below 0.95 that is within one binomial standard error is reported, not called RED (ties go to the conservative reading: RED).

Break-test checklist, answered before adopting: reused holdout — none; planted worlds only, no strategy returns are read. Hindsight labels — the lag is measured forward from first sight, never from the bar's later stamp. Small N per cell — the lag reader refuses below the order-statistic minimum (29 for a p90 at 95%). Uncounted trials — every gate run is recorded under its own artifact folder, first runs kept. Cost differences — none; the scheduler moves no fill price, only when a decision is taken; the judge reads the bound through `fill_convention`, unchanged unless a derived bound exists. Settled ruling re-opened — none: 1063 is built as ruled; 818's series choice is presented, not decided. Existing module duplicated — `execution_delay` owns order-statistic bounds and is imported, not copied; `intraday_session` owns venue clocks and is imported; `health/scheduler.py` is the nightly's light/heavy rotation, a different thing; `health/watcher.py` reads heartbeats and is the reader of the tick record.

## 6. Running it (appended 2026-11-10 after the runs; sections 1 to 5 stand as written before them)

Five amendments, each recorded in the gate's docstring with the trial that forced it. Four trials are counted, and the records of trials 3 and 4 are kept under `artifacts/mc_f131_bar_scheduler/`. Two of the amendments corrected the DESIGN, and three corrected the gate's own checks.

1. **Before any run, the bound's arithmetic was wrong (design).** Section 4 derived the bound as lag + drift + accept-to-fill, each a bound. A sum of per-part p90 bounds does not bound the p90 of the realised delay: the bars that publish after their due time are retried, and they sit in exactly that tail. `derived_bound` now reads the MEASURED close-to-decision delay from the tick record (`decision_delay_bound`, which includes lag, drift and retries as they happened) plus accept-to-fill. I5 is unchanged in rule.
2. **Trial 1 read I2 RED (design).** Scheduler p90 470 s against its registered cap of 442 s. It still beat the hourly poll's 751 s. Firing at the 95% upper bound on the p90 lag put SPY's due time at about its p99, because only 78 bars were measured, so every decision waited as long as the worst bar. Fixed in the design and not in the check: a firing is due at the measured MEDIAN lag and re-asks every 15 s until the source shows the bar. It gives up at the bound plus eight backoffs, and a give-up is recorded MISSING. Never-early still holds, because consumption requires the source to show the bar.
3. **Trial 2 read I5 RED on one pair (gate).** World 131/4's Kraken holders were all daily: 28 decisions, one short of the 29 a bound needs. So the bound read not-derivable, which is exactly what I7 requires. The pair is now excluded only when its n is truly below the minimum; an absent bound at n ≥ 29 reads RED. This is stricter than before.
4. **Two plants could not fire (gate).** Running the plants after the GREEN trial 3 showed it. `replay` could not fire because the planted world never had a gap, so "a gap collapses to one" was vacuous: a 2.5 h runner outage was added. `couple` could not fire because every daily close sits on the sub-day grid with the same source lag, so it became a fault in the shipped `bar_closes`.
5. **Trial 4 read I6 RED on every world (gate).** Amendment 4's own collapse check counted a bar closing just before the outage's end, whose lag was still running at the wake. Such a bar is decided normally afterwards, which is correct. The check now counts only the decisions that came due during the outage.

**Found by running, outside this module:** `execution_delay._binom_cdf` overflowed a float above n of about 1,000 (`math.comb(n, i) * p ** i`), and `upper_bound_rank` was O(n²). The scheduler's tick record passes thousands of ticks, and the delay record will too once fills accrue. It was fixed in its owner, not routed around. The sum is exact and unchanged up to n = 1,000, and log-space with an O(n) walk above it. The twin: the two paths give equal ranks at n = 29, 300 and 1,000 for q = 0.5 and 0.9. At n = 5,000 the ranks are 4,536 and 2,442, which match the normal approximation. `scripts/mc_f63_execution_delay.py` reads GREEN after the change.

**The result** (`artifacts/mc_f131_bar_scheduler/gate_seeds_131_521_1063_20261110_a5.json`). GREEN on all 24 worlds: seeds 131, 521 and 1063, plus fresh seed 20261110. All eight plants read RED on their own invariant. Scheduler p90 close-to-decision delay was 170 to 552 s across worlds, against the hourly poll's 571 to 3,578 s. I5 coverage was 47 of 47 pairs, every derived bound below the declared `DELAY_BOUNDS`.

**Scenarios the literature covers that the gate does not.** The gate cannot see these, and none is claimed:
- the source's own bar grid: SPY's vendor 1h bars may be session-aligned rather than clock-aligned, and the scheduler uses the UTC clock grid, so this must be checked per source before cutover;
- a daylight-saving week: the planted weeks are in October, before the US change;
- a source that re-publishes a closed bar: a restatement is F29 and CL-480's, not a lag;
- venue halts.

**Kraken measured (D), 2026-11-10 23:54 to 11-11 00:29 UTC**, `scripts/measure_publication_lag.py`, 1,000 polls at about 2 s with 1 error, record `artifacts/f131_publication_lag/kraken_ohlc_2026-11-11.json` (raw sightings beside it): 35 closed 1-minute XBTUSD bars first seen a median 1.83 s after their close (min 0.37 s, max 3.65 s); the 95% upper bound on the p90 is 3.65 s. Each figure includes up to one poll gap (about 2 s) and our clock's roughly 1 s skew against Kraken's, both in the overstating direction. Against EODHD intraday's 5 to 29 hours, a scheduler on Kraken's own bars would decide a crypto bar within seconds of its close. One run of 35 minutes, one pair, one bar size, at night: the record names those limits, and the scheduler re-measures from its own tick record once it runs. The first run (45 minutes, 11:48 to 12:33) crashed at its summary on the skew above and saved nothing; it is counted, not reported.

The planted lag distribution is lognormal. A batch source like EODHD intraday is not lognormal and is not planted: its lag is hours, and the measurement in section 2 says so without a gate.

## 7. The ruling owed: which source the live bar loop reads

Put to amos-assistant in the CL-167 shape, not self-resolved, because addendum 818 leaves the series choice for loops OPEN and Hussain's, and Hussain's instruction to self-resolve rulings stops at *"a settled ruling it re-opens"*.

## 8. Sources

- Perold, A. F. (1988), *Journal of Portfolio Management* 14(3), 4-9.
- Almgren, R. and Chriss, N. (2001), *Journal of Risk* 3(2), 5-39.
- Hasbrouck, J. and Saar, G. (2013), "Low-latency trading", *Journal of Financial Markets* 16(4), 646-679, doi 10.1016/j.finmar.2013.05.003 — https://pages.stern.nyu.edu/jhasbrou/Research/LowLatencyTradingJFM.pdf
- Baron, M., Brogaard, J., Hagströmer, B. and Kirilenko, A. (2019), "Risk and return in high-frequency trading", *JFQA* 54(3), 993-1024 — https://ideas.repec.org/a/cup/jfinqa/v54y2019i03p993-1024_00.html
- Varghese, G. and Lauck, T. (1987), "Hashed and hierarchical timing wheels", *SOSP '87*, 25-38 — summary https://blog.acolyer.org/2015/11/23/hashed-and-hierarchical-timing-wheels/
- EODHD intraday API page (vendor, B); Kraken REST OHLC documentation (venue, B).
- prod-8a's probe, `C:/t/br/lag_probe.jsonl` (D).
