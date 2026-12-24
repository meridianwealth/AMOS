# R-CL1674: the USD legs every GBP conversion reads were kept current by nothing, and the reader preferred a stale direct leg

Session A5, worktree wt-A5, 2026-12-24. F14-VENDOR-FETCH-AND-TIME hand #19; CL-1674 joined the hand
after its close F14-20261222T223612Z-624 was submitted (logged by A3 under F268 / CL-1118, vault
row in `05-build/open-items.md`); amos-assistant cancelled that close under the join rule and put
the row ahead of F276. Built on 24806de25.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/series/seam_repair.py` `cache_usd_leg`
(at 24806de25) reads `for name, inv in ((f"{ccy}USD_FOREX_daily.csv", False), (f"USD{ccy}_FOREX_daily.csv", True)):`
and `break`s on the first file that `os.path.exists`, whatever its dates; and
`adaptive_apex/testing/budget_estimator.py` `cached_gbp_rate` says of itself *"The rate is dated by
the OLDER of its two legs"* and reads only `data/cache`, never the vendor.

1. Our own data. **This is the step that answers.** `research/measure_cl1674_fx_legs.py` on the live
   `data/cache` (read-only), output `research/data/R-CL1674/legs_2026-12-24.txt`: GBPUSD and USDGBP
   both newest 2026-12-08; CAD direct 2026-12-08 against inverse 2026-12-23 (15 days lost by the
   direct-first rule), SGD the same (15 days), AUD, EUR, JPY and NZD one day each. Of 157 fx daily
   files, 79 last read 2026-11-18 to 2026-12-08 and 78 read 2026-12-22 to 24 (newest-row census of
   the same directory, 2026-12-24): refreshed or not by whichever caller last asked for the pair.
2. The failing thing's docstring: *"`{CCY}USD_FOREX_daily.csv`, else `USD{CCY}_FOREX_daily.csv`
   inverted"*. "else" states the order; it says nothing of dates. Silence is not an explanation
   (clause b).
3. Provenance and its scope: the GBPUSD sidecar reads `"fetched_on": "2026-12-08"` and
   *"disposable cache of an API fetch ... it refetches on demand"*. The demand that refetches it is a
   `market_data.get_daily(..., refresh=True)` call, and no conversion reader makes one.
4. Consumers: `runtime/pilot_quantity.pilot_quantity` (the live pilot's size, CL-1118, CL-1260),
   `scripts/t2_live_run.py`, `research/held_book.py`, `research/creation_gate.py` and the cost dial
   (CL-1185) and ADV ceiling (CL-1192) through `cached_gbp_rate`. Only the pilot's SUBMIT_INTENT
   records the age (`sizing.fx_age_days`).
5. The store: step 1.
6. The ledger: addendum 2007 (A3, F268) names CL-1674 as a residual of CL-1118/CL-1260.

## Check what exists (S3)

- `tools/capability_inventory.py --check "fx cache refresh"`: no module. Read by hand:
  `data_vendors/aux_feeds.py` is the estate's "who keeps the aux feeds current" owner (POINTERS row
  for `contracts/origin_time.py`), run each sweep by `scripts/loop_background.py` line 3869
  (`_AF.refresh_due`). Its `produce_own_volume` is the per-file refresher shape; no feed touches fx.
- `research/cell_cost._FX_PER_USD_SERIES` is the one declaration of which USD cross serves each
  listing currency (JPY, CAD, CHF, SGD, AUD, EUR, GBP). Reused, not re-chosen.
- `market_data.get_daily(refresh=True)` is the door every daily series is written through. Reused.

## Differential

1. **The reader's order** (direct first): explains CAD and SGD (15 days) and four one-day losses.
   Does NOT explain GBP: both GBP legs read 2026-12-08, so no reader order can serve a fresher GBP.
2. **No refresher** for conversion legs: explains GBP and every other stale pair, and the 79/78
   split. Separating evidence: grep of every caller of `cache_usd_leg` and `cached_gbp_rate`
   (`pilot_quantity`, `t2_live_run`, `held_book`, `creation_gate`, `budget_estimator`) finds no
   `refresh=True` fetch, and `aux_feeds.FEEDS` at 24806de25 has no fx feed.
3. **A vendor outage for GBPUSD since 12-08**: refuted, the 2026-12-23 refresh of EURGBP, CHFGBP and
   USDCAD went through the same vendor; GBPUSD was simply never asked.

Both 1 and 2 are real; 2 is the larger gap. Building only 1 would leave the GBP leg, which every
conversion uses, stale.

## Gap (R3)

**What is missing:** a producer that keeps the USD legs of every conversion current, and a reader
that, where two legs are cached, reads the fresher one. **What the system does today in their
absence:** every GBP-denominated size and cost stands on whatever day the creation loop last tested
GBPUSD as an instrument (2026-12-08), and a fresh inverse leg is passed over for a stale direct one.

**What the mechanism does that no check requires:** it keeps BOTH orientations fresh, so the reader's
choice is a fallback for one failed fetch, not the usual path; and a failed fetch is a recorded
attempt row with a six-hour retry, never a stopped sweep (the module's own rule).

## Classification

Not in the delegation interval's STOP list. No new number: the age rule (`STALE_AFTER_DAYS`, 1) and
the retry (`RETRY_AFTER_S`, 6 h) are `aux_feeds`' own, the crosses are `cell_cost`'s declaration.
No venue order, universe or compliance change; the order path is untouched. It changes which DAY's
rate the existing sizing reads, toward the transaction date (IAS 21 para 21). A bound refusing a
stale rate WOULD be a new number in a decision path, so it is NOT built (LEFTOVERS).

## Pre-mortem

Assume this failed in a month. Why?
- The release carrying it was never adopted: the standing loop still runs r20261207-0ba5bb7, so
  nothing refreshes. This is the likeliest; it is his act (CL-244), recorded as a LIMIT.
- The fresher leg is the vendor's partial current-UTC-day bar (EODHD, row B below), so a conversion
  read on the decision day reads a still-moving rate. Pre-existing for either leg; recorded as a LIMIT.
- A pair's fetch fails every pass (a delisted symbol): it is a failed row each six hours and the
  leg stays stale. The attempts log names it.
- The two legs disagree on a bad bar (NOK last-365 max gap 4.3e-2): a switch reads that bar. The
  median gap is 6e-5 to 3e-3; the CL-1201 verification gate scores each read on its sidecar.

## Research (graded)

Research leg run 2026-12-24 (research-leg agent). A/B/C per addendum 411.

| Grade | Fact | Source (what it sells) | Reading |
|---|---|---|---|
| A | A transaction is translated at the spot rate at its date | IFRS Foundation, IAS 21 para 21 (https://www.ifrs.org/content/dam/ifrs/publications/html-standards/english/2026/issued/ias21.html), standard-setter, sells nothing here | "applying to the foreign currency amount the spot exchange rate between the functional currency and the foreign currency at the date of the transaction" |
| A | **The other way:** an approximate rate is allowed, but not when rates move | IAS 21 para 22, same | "a rate that approximates the actual rate at the date of the transaction is often used ... However, if exchange rates fluctuate significantly, the use of the average rate for a period is inappropriate" |
| A | Where several rates are available, the one the cash flow would settle at | IAS 21 para 26, same | "When several exchange rates are available, the rate used is that at which the future cash flows ... could have been settled" |
| A | **The other way:** a once-a-day reference rate is information, not a dealing rate | ECB euro reference rates page (https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html), central bank | "published for information purposes only"; "Using the rates for transaction purposes is strongly discouraged" |
| B | The newest forex bar is the current UTC day, still being written | EODHD historical data API page (https://eodhd.com/financial-apis/api-for-historical-data-and-volumes), sells market data | "Crypto and forex pairs trade around the clock, so their last bar is the current UTC day" |
| B | Both directions are separate symbols, their relation unstated | EODHD supported forex list (https://eodhd.com/financial-apis/list-supported-forex-currencies), sells market data | lists EURUSD and USDEUR as separate entries |

Read-depth: IAS 21 read to 100,000 of 101,878 characters (the last 1,878 not read; EUR-Lex copy over
the fetch limit); the EODHD and ECB pages read through the fetch tool's extract, not end to end. No
source states which orientation to prefer or how stale is acceptable; no threshold is taken from any
of them. Decided on A (the transaction-date rate is the target, so the fresher cached day is
nearer it); B shaped the partial-bar LIMIT. Not used: eoddata.com pages (returned, unread).

## Reconciliation

The code (what runs) reads a cache it never refreshes, direct leg first. The vault (what was ruled)
has CL-1118 and CL-1260 FIXED on `pilot_quantity` reading `cached_gbp_rate` "at the cached cross on
or before the decision day": the intent assumed the cache was current, an **unbuilt intent**
(nothing was built to make it so). The research says the target is the transaction-date rate (A),
with an approximation tolerated only while rates are quiet. Reconciled: refresh the legs (closes the
unbuilt intent) and read the fresher one (nearer the target); refuse nothing (no sourced threshold).

## Own measurement (measured on this tree, 2026-12-24)

`research/measure_cl1674_fx_legs.py` (derived from data: the live `data/cache`, read-only), output
`research/data/R-CL1674/legs_2026-12-24.txt`. Direct and inverted-inverse legs agree on their common
days to a median relative gap of 5.4e-5 (CHF) to 3.2e-3 (JPY), last-365 max 1.5e-3 (GBP) to 4.3e-2
(NOK): reading the fresher leg moves the date, not the level. Days lost to the direct-first rule:
CAD 15, SGD 15, AUD/EUR/JPY/NZD 1. GBP: both legs 2026-12-08 (16 days at 2026-12-24).

## Simulation

No figure, threshold or policy moves (the age rule and retry are the module's own), so no `mc_`
gate is owed; the planted run is the simulation leg.

**Simulation leg (planted run):** tests/test_cl1674_fx_legs.py — plants P1 to P5 RED on 24806de25
(`research/data/R-CL1674/plants_on_head_24806de25.txt`: 7 failed, the twins T1 and T2 passed), 9 of
9 after the fix (`research/data/R-CL1674/plants_after_fix.txt`). Scenario coverage: the research
names two cases, a rate older than the transaction date (P3, P5) and several rates available (P1, T1).

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell: not a statistical claim; none applies.
- Uncounted trials: none; no rule is selected.
- Cost differences: about 10 vendor calls per pass at most (7 currencies, both orientations, only
  the stale ones), against EODHD's 100,000 a day (`aux_feeds` docstring).
- A settled ruling it re-opens: none found; CL-1118/CL-1260's ruled reader is kept, only fed.
- An existing module it duplicates: none; it is an `aux_feeds` feed in `produce_own_volume`'s shape,
  reusing `market_data.get_daily` and `cell_cost._FX_PER_USD_SERIES`.
- Broken and kept: a per-day merge of both legs was considered and dropped, it would put a seam at
  every switch between two vendor series; one file is read whole.

## Triangulation

**Agreement:** the code reading (direct first, no refresher), the store (GBP both legs 12-08; CAD
and SGD 15 days lost) and the research (transaction-date rate is the target) agree on the gap. They
DISAGREE on one point: the research gives no bound on staleness and the store shows the estate
needs one to notice; that disagreement is left as a LEFTOVER for a ruling, not resolved by a number.

## Limits

- Live only once a release carrying the build is adopted (his act, CL-244).
- The newest fx bar is the vendor's partial current-UTC-day bar (B); a same-day read reads it.
  Pre-existing for both legs, not changed here.
- No reader refuses a stale rate; a bound is a new number (STOP class). The pilot records the age.
- HKD and KRW have no cached cross and stay a priori in `cell_cost` (unchanged).
