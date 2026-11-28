# R-F14 — vendor fetch memory, session-aware floor, ruled calendars, origin time, aux producers

*Cluster `F14-VENDOR-FETCH-AND-TIME` (CL-10, CL-16, CL-66, CL-72, CL-214),
session prod-49, 2026-10-19. Gate: `scripts/mc_f14_fetch_and_time.py`.*

## 0. Pre-registration

Written before the gate's first complete run; the gate's own docstring
carries the same text and one dated amendment (I2's per-sweep bound, added
before the first complete run, and why).

* **I1** the real `fetch_memory`, replayed over the creation loop's dated
  record, saves ≥ 50% of repeated failed asks and defers ≤ 1% of asks that
  succeeded.
* **I2** in a seeded arena (the rates of `scripts/mc_exception_handling.py`
  arena 1) it spends fewer requests and throttles than ask-always, loses ≤ 5%
  of useful fetches overall and ≤ 20% in any one sweep, and parks no healthy
  key as a refusal.
* **I3** the session-aware floor admits no series under 504 trading days,
  refuses nothing the old floor admitted, leaves every `.CC` series at its
  old floor, and admits at least one session series the old floor refused.
* **I4** the ruled calendars cost no cached series a trusted bar, and every
  newly trusted FX bar was observed after every measured candidate close.
* **I5** a polled feed repeating at the rate measured on Kraken reads stale
  ≤ 1% of polls; a frozen feed is refused within the ladder in every world.
* **I6** no producer writes an `artifacts/` original.
* **I7** every measured refusal shape classifies REFUSAL; no 429 does.

## 1. Station 1 — each row re-verified, and four restated

| row | the row says | measured 2026-10-19 |
|---|---|---|
| CL-66 | 38,408 of 163,090 rows carry an exception; 1,538 cells ≥ 10 repeats, worst 151 | **107,151 of 342,254**; 3,015 (cell, error) pairs ≥ 10, worst **209** (XAUUSD.FOREX@1h/4h/8h) |
| CL-66 | "MalformedVendorResponseError 5,436" | 13,223 rows over 206 symbols — and **they are not malformed**: EODHD answers an unknown ticker with HTTP **404** `Ticker Not Found.` (text/html); `http_client` handed the body to `.json()`. Probed: 10 of 10 symbols sampled across the frequency range |
| CL-66 | (not stated) | the intraday path kept the status only in its sentence and called every status "the plan's entitlement" — 57 asks each for 300.HK and the `.TSE` names in the dated week |
| CL-16 | "zero have ever reached a gate" | **refuted**: 2,665 intraday cells were judged (1,898 crypto, 767 other). The majors were tried ~1,000 cells each |
| CL-16 | (not stated) | since the interval-aware floor (X18, addendum 493) almost no session-venue intraday series passes it: the floor counts 96 bars a day at 15m, and a US equity holds 26–31. SPY: 39,399 15m bars (six years), floor 48,384 |
| CL-72 | the ticker stamp `time.time()` in the live Kraken adapter | **four** adapters: also `connectors/{kraken,binance,ibkr}_adapter.py` |
| CL-10/214 | four files, 32–33 days stale | 55–56 days stale; the leader price is read from the estate's own cache already (CL-214) |

The refused-key measurement used for the park interval: of **1,426** keys the
loop ever saw refused, **4** later answered — one newly listed ticker
(TELWY.US) with 3 bars, which needs 504 days before any cell can use it.

## 2. Sources, graded

| Grade | Source | What it says, verbatim where read |
|---|---|---|
| A | RFC 9110 §15.5.5 (IETF Internet Standard) | *"A 404 status code does not indicate whether this lack of representation is temporary or permanent"* — so a refusal is parked, never permanent |
| A | RFC 9110 §10.2.3; RFC 6585 §4 | Retry-After is delta-seconds or an HTTP-date; a 429 *"MAY include a Retry-After header"* |
| A | Huang et al., *Metastable Failures in the Wild*, OSDI 2022 | *"By far, the most common sustaining effect is due to the retry policy, affecting more than 50% of the studied incidents"* |
| A | Bronson et al., HotOS 2021 (peer-reviewed workshop) | metastability *"occur[s] in open systems with an uncontrolled source of load"*; retries are the commonest sustaining mechanism |
| A | OpenTelemetry Logs Data Model (CNCF spec) | `Timestamp`: *"Time when the event occurred measured by the origin clock"*, *"may be missing if the source timestamp is unknown"*; `ObservedTimestamp`: *"Time when the event was observed by the collection system"* |
| A | Akidau et al., *The Dataflow Model*, PVLDB 8(12) 2015 | event time vs processing time; *"an inherent and dynamically changing amount of skew between the two domains"* |
| A | HKEX, ASX, TSX, KRX own trading-hours pages | the hours, auctions, lunch break, early closes and 2026 holiday lists registered in `runtime/session_calendar.py` |
| A | Kraken REST docs (Ticker, Trades, Spread, Time) | the Ticker's fields a, b, c, v, p, t, l, h, o carry **no timestamp**; Spread and Trades entries carry a time |
| A | Lo & MacKinlay 1990, J. Econometrics 45 | non-synchronous trading — CITED AND NOT QUOTED beyond the abstract; it shapes nothing beyond the premise that a last trade's time is not the quote's |
| B | Google SRE book ch. 21–22 (Google sells cloud) | *"Always use randomized exponential backoff"*; *"A request will only be retried as long as this ratio is below 10%"*; *"Don't retry permanent errors"* |
| B | Brooker, AWS Builders' Library / AWS blog 2015 (AWS) | *"The no-jitter exponential backoff approach is the clear loser"*; full jitter does least work; *"retry at a single point in the stack"* |
| B | **Brooker 2022, against**: *"Circuit breakers are designed to turn partial failures into complete failures"*; *"What is Backoff For?"* — *"Backoff is only a good retry policy in systems with small numbers of sequential clients"* | shapes the breaker: refusals never feed it |
| B | EODHD API limits page (the vendor) | *"Failed lookups are charged"*; 1,000 requests a minute; 402 when the daily allowance is spent, *"Wait for midnight GMT"* |
| B | Binance Spot API errors and limits (the vendor) | -1121 *"Invalid symbol"*; 429/418 with Retry-After; IP bans *"from 2 minutes to 3 days"* |
| B | FXCM rollover page (a broker) | *"5 PM EST in New York is considered the beginning and end of the Forex trading day"* |
| C | babypips forum thread | FX daily bars use 17:00 NY *or* midnight GMT by feed — leans on nothing, but names the ambiguity the measurement then found |
| E | EODHD's FX daily cutoff | **undocumented** (the vendor's EOD page gives no cutoff) — measured, §3 |

## 3. Measured on this tree

* **FX daily cutoff** (157 FX pairs, 1h vs daily, 2021-onward): the nearest
  1h close per pair is 16:00 New York for **98**, 17:00 NY for 23, 00:00 UTC
  for 21, 18:00 NY for 7. The minimum moves one UTC hour with DST, so the
  cut is New York-anchored for most pairs and not for all.
* **Session venues' daily closes** match the last regular-session 1h bar:
  HK 07:30 UTC (1,755 of 2,520 days), KO 06:00, LSE/SW 15:30, TO/US 20:00.
* **Bars per trading day** (15m): HK 22, AU 24, KO 24, TO 26, LSE 34, SW 33,
  FX 93, `.CC` 96.
* **Kraken polled feed** (330 polls, BTC/ETH/XRP, 2026-10-19): the Ticker
  content repeated on 20 polls, never more than **2** in a row; the venue's
  own spread/trade time aged at most 19.9 s; the last trade alone up to 32 s.
* **Floor before/after** (live cache, 15m and 1h): **988** session-venue
  series newly admitted, the shortest holding **614** trading days; `.CC`
  226 → 226; no series lost.
* **Calendars before/after** (cached daily `.FOREX/.HK/.AU/.TO` at each
  sidecar's own `observed_at`): 212 series move UNDETERMINED → SESSION_CALENDAR;
  **171** regain their final bar (all 21 HK, 10 AU, 24 TO; 116 of 157 FX); none
  loses one.
* **Producers, real run** in a scratch root: on-chain current to 2026-10-19
  (6,499 rows); breadth 633 live constituents, 23,780 rows added, current to
  2026-10-16 (Friday); 2 share-class tickers answered 404 under their roster
  spelling — the hyphen fallback was added.

## 4. Simulated

`scripts/mc_f14_fetch_and_time.py`, seeds 20261019 and 14 plus the run day:
**GREEN on all seven invariants, every seed; 7 of 7 plants RED.** Run twice
and diffed: identical once the replay's input was fixed at a cut (the first
pair differed in I1 alone, by 17 rows the live loop had appended between runs).

| invariant | twin (seed 20261019; the other seeds agree) | plant that turns it RED |
|---|---|---|
| I1 replay, the loop's dated record | **21,087 of 22,659 failed asks saved (93.1%)**; **0 of 41,006** successful asks deferred | `breaker_counts_refusals`: 16.6% of successes deferred |
| I2 arena, 40 worlds | requests 546,583 vs 720,000 ask-always; throttled 1,500 vs 120,000; useful fetches 542,667 vs 461,699 (ask-always loses its own to the throttle); worst single sweep lost 0; false_permanent 0 | `throttle_as_refusal`: 1,721 healthy keys parked as refusals |
| I3 floor, live cache | 1,894 series; 988 session series newly admitted; 0 violations | `floor_24h`, `floor_none` |
| I4 calendars | 212 series; 171 regain a bar; 0 violations | `fx_close_early` |
| I5 origin, 200 worlds | healthy false-stale 0.0; 200 of 200 frozen feeds refused in time | `origin_is_observed` |
| I6 files | the frozen original byte-identical; readers resolve the live copy | `producer_to_artifacts` |
| I7 classification | Binance -1121, EODHD 404, 'served no' all REFUSAL | (exercised by I2's throttle plant) |

**What running it found that reading it did not** — four of the gate's own
defects, each fixed before the record was kept:
1. The first run read the historical EODHD 404s as FAULTs (the store had
   recorded them as "malformed" with no status), opened the EODHD breaker and
   deferred 11% of real successes: the replay now records the status the
   fixed client records (10 of 10 sampled symbols probed as 404).
2. The second run still deferred 5.9%: the intraday path's 404s carried
   their status only in the sentence — fixed at the source in `market_data`.
3. **The arena cannot catch the breaker plant** (its absent keys are
   scattered, so five refusals never come in a row; the real universe
   clusters them). The REPLAY catches it. The R24 declaration says I1.
4. I1's first metric (saved / repeated failures) read 1.03 under that plant —
   a deferral can save a key's first failing ask too. The share is now of all
   failed asks; the decision is unchanged (twin 0.931).


## 5. Reconciliation — code, vault, research

* **The vault's ruling vs R-TB-3 (FX).** Addendum 768 says *"FX by IBKR's own
  published FX session (the 17:00 New York close convention, cited from
  IBKR's page, never assumed)"*. R-TB-3 rules that the clock is a property
  of the SOURCE, and the source of the cached FX bar is EODHD, not IBKR.
  IBKR's page could not be found (research agent), EODHD documents no
  cutoff, and the data are mixed (§3). The two owners disagree (R4(a)), and
  the reconciliation keeps both: the **session state** is 17:00 NY as ruled,
  and the **daily bar's close** is registered at the LATEST measured
  candidate, 00:00 UTC next day, which never trusts an open bar under any
  convention the data admit. Provisional **R-F14-1**, §6.
* **The vault's X18/R7 ruling vs the code (CL-16).** The ruled meaning is
  *"504 days of history"* in *"equity trading days"*; the code carried it at
  24 trading hours a day. The code changed, not the check: both structural
  pins (`floor = hunt_floor_bars(hunt_iv)`, `if len(series) < floor:`) stand,
  and the floor in bars is now measured on the series. Provisional
  **R-F14-2**, §6.
* **The row vs the code (CL-66).** The row prescribes a breaker at k=5 and a
  10% budget. The research (Brooker 2022, B, *against*) says a breaker turns
  a partial failure into a total one on a sharded vendor; the build keeps
  the breaker and feeds it FAULTs only. That is a narrowing of the row's
  remedy, not a departure from its intent, and it is the one design choice
  the arena's breaker plant exists to test.
* **Two of the row's own figures were the defect it describes.** The
  "MalformedVendorResponseError" class is a lost 404, and the gate's first
  run read the historical 404s as FAULTs, opened the EODHD breaker and
  deferred 11% of real successes. Found by RUNNING the gate (memory:
  *replay before claiming a check catches*); the replay now records the
  status the fixed client records, and the intraday path carries its status
  too (the second run's 5.9% deferral was those).

**Agreement:** the three legs agree on the mechanism of every build — the
standards (A) say a 404 is not permanent and the data's time is not the
observer's; our stores show a refused key almost never answers later, a live
ticker almost never repeats for long, and session venues hold a fraction of
24 hours of bars; the simulation shows the memory saves nearly every repeated
failed ask without deferring successes, the floor admits nothing short, the
calendars cost no bar, and the polled rule catches every frozen feed. They
DISAGREE on one value — the FX daily cutoff — and the build takes the
conservative reconciliation and routes it as R-F14-1.

## 6. Provisionals (self-resolved, break-tested)

*Dated note 2026-10-19: R-F14-2 RATIFIED by Hussain, "yes", option (a) (ledger addendum 798). R-F14-1 stays the interim (a) until the FX aligned-candle build he approved for F14 (addendum 797) supersedes it.*

* **R-F14-1** — the FX DAILY BAR's close is 00:00 UTC of the next day (the
  latest measured candidate), while the FX SESSION is 17:00 New York as ruled.
  Options: (a) as built; (b) 17:00 NY literally, which would trust a bar on
  the 21 pairs whose cut measured nearer UTC midnight up to three hours
  early; (c) per-pair cutoffs from the measurement. Break test: I4 (no bar
  trusted before any candidate close; the `fx_close_early` plant RED).
  Recommendation (a).
* **R-F14-2** — the hunt floor at an intraday interval is 504 × the series'
  own median bars per trading date, capped at the 24-hour figure. Options:
  (a) as built; (b) per-venue session lengths from the calendar (needs every
  venue registered — 768 left most unregistered); (c) the old floor. Break
  test: I3 (nothing under 504 trading days admitted; `floor_24h` and
  `floor_none` RED). Recommendation (a).

Engineering's, stated not routed (CL-66's own row: *"the taxonomy and the
budget are engineering; the only number chosen is the breaker's k"*): the
park (28 d), backoff (1 h base, 7 d cap, full jitter), breaker (k = 5, 30 min
doubling to 6 h), budget (10%, floor 10), the origin ladder (6 polls, 30 s
floor), and the producers' cadence (1 day; 4 for trading-day feeds).

## 7. What this does NOT do (LIMITS)

* Venues other than the four ruled stay UNDETERMINED by addendum 768's own
  fallback (`.KO`, `.SW`, `.TSE`, `.SG`, `.CO`, `.AS`, `.PA`, `.XETRA`). The
  measurement above says `.KO` and `.SW` close on their session's last bar;
  extending the registration is a recommendation to Hussain, not a fault.
* HKEX's holidays (lunar, published yearly) and every venue's Easter dates
  are declared KNOWN_GAPS: they affect the session STATE, not a bar's close.
* The Kraken origin is UNCHANGED_SINCE, an observer's inference; the venue's
  own Spread/Trades times would date the quote itself at two more requests a
  poll. A venue-time origin (WebSocket v2 ticker with `event_trigger=bbo`) is
  the better instrument and is not built.
* Hash rate and TVL are REVISED series: a refresh restates the past. Each
  refresh's digest is recorded in `data/aux/vintages.jsonl`; no verdict is
  re-run on account of a restatement here.
* The code reaches the standing loops only through a release (CL-244); no
  loop was restarted.
