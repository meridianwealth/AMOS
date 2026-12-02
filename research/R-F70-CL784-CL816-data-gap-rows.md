# R-F70-CL784-CL816 — a holed BTC archive nothing refuses, and what CR-DATA-ACTS still owes

*Cluster `F70-DATA-GAP-OPEN-ITEMS`, rows CL-784 and CL-816. Session A3, worktree wt-A3,
from 2026-12-02 (batch B-2026-12-02, Hussain: "batch approved and sessions cleared with build
order called"). The CL-816 ruling cell reads **YES — (ii) only if another vendor means buying a
feed**; that question is R-CL816-1, researched below by the four ruled steps, each in its own
commit. Every measurement here was read on the LIVE tree
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, read-only, on 2026-12-02.*


## 0. What the two rows say, and what was found on our stores

| row | says | found |
|---|---|---|
| CL-784 (D9 `HC-DQ-BTC-NOV2025`) | `data/BTCUSDT_1d_full.csv` holds no bar for 2025-11; three loop scripts read it; nothing refuses the holed series or names the runs it fed | The hole is ONE run: 2025-10-31 then 2025-12-01, 30 bars missing, at bar index 2997 of 3180. The archive's own sidecar already says so (*"one at 2678400s — a 31-day gap ... whether a 31-day hole is acceptable for a given use is the caller's judgement"*), and `series.provenance.load_and_verify` reports `multiples_seen` (1, 31). **No reader calls it**: `scripts/loop_first_pass.py` `_load_btc` (:104) opens the CSV directly. The readers are **six** scripts, not three: `loop_first_pass`, `loop_kk_queue` (:165, :323), `loop_extended_pilots`, `loop_ku_pass` (:102), `loop_ku_continue` (:199), `loop_open_universe` (:133, :234), all through `fp.INSTRUMENTS[...]["load"]`. `scripts/fetch_crypto_universe.py` `_existing_btc` (:59) reads it only as an overlap cross-check against the vendor fetch, where a hole means 30 fewer overlap days and feeds no run. |
| CL-784, the runs it fed | "nothing names the runs it fed" | `data/trials/kc4_pool.jsonl`: **44 trials** labelled `BTC-USD 1d`, `BTC-USD 1d (proxy BTCUSDT)`, `ISUS/BTC-USD 1d (proxies SPY, BTCUSDT)` and `24/7 class, 1d (BTC-USD)`, **all dated 2026-08-28**; the six scripts' outputs in `data/forward/` all carry mtimes of 2026-08-28. Every BTC trial after that date reads `BTC-USD.CC 1d` (the cache, 0 gaps, 30 bars in 2025-11). The holdout boundary of the archive (`holdout.boundary_for_dated`) is index 2385 (2024-02-27): the hole sits in the HELD-OUT quarter. The development-window reads (`dev ... over 2181 bars`, the edge screens' "development window only") end before it; the one row that read the held-out quarter is a judge row, **`judge FAILED`**. No PASS stands on the hole. |
| CL-816 (i) | the US intraday pre-sample from 1m bars (before October 2020) is never fetched | The ruled re-judgement runs on **tier 1 only** (R-F70-4, RATIFIED in addendum 722). Measured with `presample_rejudge._rows` and `data_gaps._sufficiency_failures`: 1,422 sufficiency failures; US intraday 212 (15m 15, 1h 68, 4h 105, 8h 24), **tier-1 (near-miss) US intraday: 0**. And `presample_rejudge.targets_from_rows` drops every non-`1d` failure with `continue` — an intraday near-miss, the day one appears, would vanish from the target list without a word. |
| CL-816 (ii) | 105 vendor-side stale or seam series stay parked with no alternate source | It is now **351 CLEAN_SERIES parks on 178 distinct series** (`data/loop_state/bg_parked.jsonl` through `data_gaps.current`): stale_age_days 249, splice_seam 73, frozen_feed 17, identity 10, quantised 2. Of them, **141 are crypto** and **37 are not**. |
| CL-816 (iii) | 174 exhausted instruments wait on the calendar | No build (the row says so); the calendar is the cure (addendum 614). |

## 1. Step 1 — each option for R-CL816-1 broken alone on our stores

The ruled question: may a parked vendor-defect series be cured by ANOTHER vendor, where that means
buying a feed? Four options, each broken against `bg_parked.jsonl`,
`data/cache/kraken_reference_prices.json` (the venue snapshot the identity gate reads, F14 /
CL-552) and `data/cache/binance_ohlcv/` (1,615 files; a file there means Binance served the coin).

**O-A — buy a second commercial feed for every parked series.** Broken by what it could cure.
Every one of the 141 crypto series already has a FREE source the estate declares: 134 are listed
at Kraken today (our execution venue, `data_vendors/routing.py` names it the crypto fallback) and
86 have Binance bars cached; **141 of 141 have at least one, 0 have neither**. Of the 37
non-crypto, a purchase cannot cure the universe defects: six are ISO currency codes listed as US
tickers (`AUD.US`, `BRL.US`, `MYR.US`, `SEK.US`, `THB.US`, `TWD.US`), three are self-crosses
(`EUREUR`, `GBPGBP`, `USDUSD`.FOREX), and the JPY-base and MXN-base crosses (`JPYAUD` ... `JPYUSD`,
`MXNAUD` ... `MXNZAR`) are quantised or frozen because the quote is a tiny number printed to fixed
decimals — a property of the quote convention, which another vendor printing the same convention
repeats. The splice seams on ADRs (`AJNMY`, `BYDDY`, `CSUAY`, `NJDCY`, `RHHBY`) and on
`USDMXN`/`CHFMXN` (the 1993 peso redenomination, "record 1993-01-01 x100") are route 5's dated
record, which needs no vendor. What is left for a purchase is a handful (`PHYS.US`, `PSLV.US`,
`MCK.US` and the few un-explained crosses). **Breaks: it buys a feed for under a tenth of the
problem.**

**O-B — the free venue sources, kept as their OWN series.** Broken by depth and by basis. Kraken's
public OHLC returns 720 candles per interval and cannot page back (measured, recorded in
`kraken_ohlc_fallback.py`): 720 daily bars are 1.97 years, under the ruled pre-sample size
`FRESH_BLOCK_YEARS` 2.71, so a Kraken-only daily series cannot pass the history floor for most
families on day one. Binance klines page back to listing, but 55 of the 141 are not cached from
Binance. And a venue series is ANOTHER QUANTITY from the EODHD composite: the BTC archive (Binance)
against the cache (EODHD composite) measured median 0.09%, p95 1.27% and max 10.5% apart over 3,180
shared days. **Breaks: never spliced; a venue series is a new series with its own vendor key, its
own history floor and its own identity check, and the Kraken-only ones park on HISTORY, not on a
defect.** That is a re-keyed park, not a cure that loses nothing.

**O-C — leave all 351 parked (today).** Broken by the knock-again. The park's trigger is *"the
series record changes (a refetch or a repair writes a new sidecar), never the passage of time
alone"* (`remedy_routes.walk`). For a series the vendor has stopped updating (74 of 98 stale
instruments are a year or more old, the oldest 1,017 days), no refetch ever changes it, so the park
is permanent while the venue trades the coin. **Breaks: it keeps 141 tradeable crypto instruments
out of the hunt for a fault in one vendor.**

**O-D — drop the dead and the degenerate from the universe.** Broken by who decides. The nine
degenerate symbols are universe-file defects and their removal is cheap and right; but removing a
crypto instrument the venue still lists, because one vendor is stale, removes a tradeable
instrument — the universe is in the delegation interval's STOP list (FIX_DRILL step 6). **Breaks:
only the nine degenerate entries are a defect anyone can remove; the rest is not ours to drop.**

## 2. Step 2 — the sources, graded, quoted from what was read

Gathered 2026-12-02 by a research leg (no web text was read by this session itself; each quote is
the leg's copy of the page it fetched, with its URL). Sources read as an ABSTRACT only are marked
so, and are NOT USED to decide.

| Grade | Source | Read | Quoted | Used for |
|---|---|---|---|---|
| A | Makarov & Schoar (2020), *Trading and arbitrage in cryptocurrency markets*, JFE 135(2) — the authors' own summary, http://corpgov.law.harvard.edu/2019/09/21/trading-and-arbitrage-in-cryptocurrency-markets/ | authors' summary, full | *"often persist for several hours, and, in some instances, days and weeks."*; *"the price deviations between exchanges in the same country typically do not exceed 1%, on average."* | Two venues' prices are not one quantity: a venue series is kept as its OWN series, never spliced onto the composite (O-B), which our own BTC overlap (median 0.09%, max 10.5%) measures again. |
| B | CF Benchmarks, *Suitability analysis of the CME CF BRR*, May 2023, https://www.cfbenchmarks.com/blog/suitability-analysis-of-the-cme-cf-brr-as-a-basis-for-regulated-financial-products-may-2023 — **sells** the CME CF reference rates and licenses them | full text (blog) | *"With no pre-set weights, potential manipulators cannot target one platform for the conduct of manipulative trades."*; *"no individual cryptocurrency exchange exhibits a deviation percentage above 4.59% during this period"* | THE SOURCE ARGUING THE OTHER WAY: a paid consolidated reference rate is more robust than one venue. Scope: BTC only, a one-hour London window; a self-assessment. It argues for a consolidated rate as a BENCHMARK, not that a venue's own history is the wrong series for an account that trades on that venue. |
| A | Alexander & Dakos (2020), *A critical investigation of cryptocurrency data and analysis*, QF 20(2) | ABSTRACT ONLY this run | *"Less than half the crytocurrency papers published since January 2017 employ correct data"* | NOT USED to decide; shapes only (aggregator data is a known hazard). |
| E | Blanchet, Hernandez, Nguyen, Pelger & Zhang, arXiv 2102.12736 | ABSTRACT ONLY | *"this practice may result in a look-ahead-bias in the future performance on the downstream task."* | NOT USED to decide. For CL-784: imputing missing returns before fitting can leak; read with the next row. |
| A- | Slipetz, Falk & Henry, arXiv 2301.13144 | ABSTRACT ONLY | *"The Kalman filter excelled at handling missing data under most conditions."* | NOT USED to decide; the other way for CL-784: a missing run can be handled by a model, so a refusal is a choice, not the only honest answer. |

**Searched and not found:** a source arguing for or against splicing two crypto venues, and one on
gap handling for a daily 24/7 crypto series. Unreadable (403): *Aggregate Confusion in Crypto
Market Data* (Management Science, doi 10.1287/mnsc.2025.00611) — on point, worth reading by
another route before any purchase is ever argued.

## 3. Step 3 — the options refined, and the recommendation

**RECOMMENDATION (R-CL816-1, PROVISIONAL): buy no feed.** Grounds, each from Step 1 or Step 2:

1. Every one of the 141 parked crypto series has a free source the estate already declares: the
   execution venue (Kraken, 134) or Binance (86 cached); 0 have neither. A purchase buys nothing
   for them.
2. Of the 37 non-crypto, the six currency-code tickers and three self-crosses are universe-file
   defects, and the JPY- and MXN-base crosses are quantised by their own quote convention. No
   second vendor cures either; the ADR and peso-redenomination seams are route 5's dated record.
   A purchase could cure at most the few left (`PHYS.US`, `PSLV.US`, `MCK.US`, two or three
   crosses), which is under a tenth of the 178 series.
3. The B source arguing for a paid consolidated rate argues it as a manipulation-robust BENCHMARK
   for BTC. It is not evidence that a composite is the right research series for an account that
   trades on one venue. The A source says venues stay apart for days, which is why O-B keeps a venue
   series as its OWN series.

**Refined O-B, the route this recommends, and NOT built in this cluster.** A crypto series parked
CLEAN_SERIES at the daily vendor is offered the venue route: `data_vendors/routing.py`'s
`Route(CRYPTO, "1d", "eodhd")` gains the fallback the intraday routes already carry (Binance, then
Kraken). The venue series is keyed by its vendor, as `routing.refusal_key` already allows. It is
judged as a NEW series, with its own history floor, identity check and holdout boundary, and is
never spliced onto the composite. Kraken-only coins (720 daily bars, 1.97 years) park on HISTORY,
which the calendar cures. This changes the creation loop's data path, so it is its own row (logged
through the door, below), not a rider on this cluster.

**O-D refined:** only the nine degenerate symbols are named for removal from the universe file,
for Hussain, because the universe is in the delegation interval's STOP list. Nothing is removed
here.

**What a NO would cost.** If Hussain rules to buy a feed, the only series it could serve are the
residue named in point 2. The recommendation carries the list so that ruling can be costed.

## 4. Step 4a — pre-registration (committed before the gate script exists)

**Gate:** `scripts/mc_rcl816_1_alternate_coverage.py`, committed ALONE after this section. It is a
deterministic replay of the stores, not a Monte Carlo: no randomness, so no seed.

**What it reads, at run time and read-only:** `data/loop_state/bg_parked.jsonl` through
`data_gaps.current`, the PARKED rows of kind CLEAN_SERIES; `data/cache/kraken_reference_prices.json`
`prices`; and the file names under `data/cache/binance_ohlcv/`. `--root` names the tree, default
the live tree.

**Classes, one per distinct series, fixed here before any run:**
- FREE_ALTERNATE: a `-USD.CC` symbol whose base is priced in the Kraken snapshot, or has a
  `binance_ohlcv` file whose name starts with the base.
- UNIVERSE_DEFECT: a `.US` symbol whose stem is an ISO 4217 code in the gate's fixed list
  (AUD BRL CAD CHF CNY EUR GBP HKD INR JPY KRW MXN MYR NOK NZD SEK SGD THB TWD USD ZAR), or a
  `.FOREX` symbol of six letters whose base equals its quote.
- DATED_RECORD: a non-crypto series whose every parked check is `splice_seam` (route 5 cures it
  with a dated record and no vendor).
- PURCHASE_ONLY: everything else.

**Criterion, chosen a priori:** the verdict is **NO-PURCHASE** when PURCHASE_ONLY is at most 0.10 of
the distinct series. Otherwise it is **COST-A-FEED**, which means the purchase question is worth
costing and is put to Hussain. The reasoning for 0.10: a recurring feed fee bought to cure a
research-data defect is worth costing only if it reaches a material share of what is parked. One
series in ten is the line below which the residue is better named and left parked. This is not
measured.

**Plants:**
- P-NOALT: one crypto series with neither source is added; it must read PURCHASE_ONLY.
- P-DEGEN: `USDUSD.FOREX` and `TWD.US` are added; both must read UNIVERSE_DEFECT.
- P-FLIP: thirty synthetic PURCHASE_ONLY series are added; the verdict must flip to COST-A-FEED.
- TWIN: the store as read, no plant.

**Outcome:** the gate prints the counts per class, the PURCHASE_ONLY list and the verdict. Its
result is reported against this section's commit, whichever way it goes.


**Agreement:** stated before the gate runs, and restated with its results. The measured leg (Step
1: 141 of 141 crypto series have a free source) and the A source (venues stay apart, so a venue
series is its own series) agree on O-B. The B source DISAGREES: it argues for a paid
consolidated rate. It does so as a benchmark for BTC, not as a research series for a one-venue
account, and that scope is why it does not decide here.

## 5. Step 4c — results, against the pre-registration at c633ebf9, gate 5a5d9364

Run 2026-12-02 on the live tree, read-only. `py -3.14 scripts/mc_rcl816_1_alternate_coverage.py --plant P`:

| plant | total | FREE_ALTERNATE | UNIVERSE_DEFECT | DATED_RECORD | PURCHASE_ONLY | share | verdict | invariant |
|---|---|---|---|---|---|---|---|---|
| none (twin) | 178 | 141 | 9 | 10 | 18 | 0.1011 | **COST-A-FEED** | n/a |
| noalt | 179 | 141 | 9 | 10 | 19 | 0.1061 | COST-A-FEED | held (the plant read PURCHASE_ONLY) |
| degen | 178 | 141 | 9 | 10 | 18 | 0.1011 | COST-A-FEED | held (`USDUSD.FOREX` and `TWD.US` read UNIVERSE_DEFECT; both were already in the store, so the count did not move) |
| flip | 208 | 141 | 9 | 10 | 48 | 0.2308 | COST-A-FEED | held, but **it proves nothing**: the twin was already COST-A-FEED, so this plant could not show a flip. Stated, not re-run. |

PURCHASE_ONLY (18): `JPYAUD`, `JPYCAD`, `JPYCHF`, `JPYEUR`, `JPYGBP`, `JPYNZD`, `JPYSGD`, `JPYUSD`,
`MXNAUD`, `MXNEUR`, `MXNGBP`, `MXNUSD`, `NZDSEK`, `ZARCHF`, `ZARGBP` (.FOREX), `NJDCY.US`, `PHYS.US`,
`PSLV.US`.

**The pre-registered verdict is COST-A-FEED, by 0.0011: one series over the line.** It goes against
Step 3's recommendation and is reported as it fell. **The restated recommendation follows the
gate**: the purchase question is worth COSTING, and it is Hussain's, because a spend is a live act.
Until he rules, the PROVISIONAL default is to buy nothing and leave the 18 parked by name.

**What the pre-registration missed, recorded and NOT applied to this verdict.** Step 1 argued that
the JPY- and MXN-base crosses are quantised by their quote convention, which another vendor printing
the same convention repeats. The classes did not carry that argument, so the 12 read PURCHASE_ONLY.
Moving them now would change the check after seeing its result (R3). The argument is itself
untested. **E, worth pre-registering:** derive each inverted cross from its direct pair
(`JPYUSD` = 1 / `USDJPY`, which the vendor serves at full precision). That would cure all 12 with no
vendor. If it holds, PURCHASE_ONLY falls to 6 of 178 (0.034). It is a new route with its own
measurement, and it goes to the venue-route row, not into this verdict.

**Simulation leg:** scripts/mc_rcl816_1_alternate_coverage.py

**Agreement, restated with the gate.** The measured leg and the A source agree on the crypto
majority: 141 of 141 have a free venue source, kept as their own series. The gate DISAGREES with
Step 3 on the residue: 18 series, 0.1011, over the pre-registered 0.10. So the purchase question is
costed rather than closed. The B source's case for a paid consolidated rate does not bear on the
residue, which is FX crosses and three US names, not BTC.

## 6. The drill for the build (CL-784, and CL-816 (i))

**Route (R4).** CL-784's defect claim, file and quote: `scripts/loop_first_pass.py` `_load_btc` read
`rows = list(csv.DictReader(open(REPO / "data" / "BTCUSDT_1d_full.csv")))`. Answered at step 2, the
failing thing's own docstring: the archive's sidecar says *"whether a 31-day hole is acceptable for
a given use is the caller's judgement"*, and the caller made no judgement. Step 5, the store
(`kc4_pool.jsonl`), named the 44 runs. CL-816 (i), file and quote:
`presample_rejudge.targets_from_rows`,
`if f["interval"] != "1d" or (tier1_only and not f["near_miss"]): continue`. Answered at step 4,
who consumes: the ruled tier-1 re-judgement, which has 0 intraday cells today.

**Differential.** CL-784: (a) a defective archive that a Binance refetch cures; (b) readers with no
continuity check on a 24/7 calendar; (c) readers pointed at a superseded source. All three are
true. (b) is the gap because it is the one that RECURS: a refetched archive still has no reader
that would refuse its next hole. (a) is a data act on a frozen file no runner has read since
2026-08-28. (c) would change the identity of 44 recorded trials (`proxy BTCUSDT`). CL-816 (i):
(a) a missing fetch; (b) no consumer for the fetch. The store separates them: 0 tier-1 intraday
cells, so (b). Under (b), the defect that remains is the silent drop.

**Gap (R3).** Missing: a refusal of a holed continuous-calendar series at the loader, naming each
run; a record of the runs the hole fed; and a target list that names an intraday tier-1 cell. In
their absence: six scripts computed a 31-day move as one daily return; nothing said which 44
trials did; and an intraday near-miss would vanish from the re-judgement list. **What the mechanism
does that the check does not require:** `missing_runs` and `require_continuous` live in
`series/provenance.py`, for any 24/7 series, not only BTC. The refusal NAMES a whole alternate
series and refuses to splice it. An intraday target is never handed the instrument's DAILY block,
which a naive un-dropping would have done.

**Classification.** No money, venue order, universe or compliance change. No §51/§46.3 amendment. No
append-only rewrite, no external send. No new number in a decision path: the refusal is exact (any
multiple above one), not a threshold. CL-816 (ii)'s spend is NOT built; it is R-CL816-1, Hussain's.

**Pre-mortem.** If this fails in a month: (1) a script is re-run on the archive and refuses. That is
the intent; the message names the whole series. (2) A caller puts a session-calendar series through
`require_continuous` and refuses every weekend. It is opt-in and the docstring says so; pinned by
`test_the_check_stays_opt_in_a_session_calendar_still_loads`. (3) A runner prints the intraday
listing as a failure. `run_presample_rejudge` prints a skip as SKIPPED with its reason (:172).

**Reconciliation.** Code: the check existed (`load_and_verify`) and was unwired, which is an
unbuilt intent. Vault: D9 `HC-DQ-BTC-NOV2025` OPEN; CL-816's ruling cell holds only (ii). Research:
venues stay apart (Makarov & Schoar), so the cache is named and never spliced. Two abstract-only
sources argue that a gap can be modelled, not refused; NOT USED. The estate's rule against a return
across a hole is the same rule F70 applied to splits.

**Own measurement:** measured on the live tree, read-only, 2026-12-02. The stores were
`data/BTCUSDT_1d_full.csv`, `data/cache/BTC-USD_CC_daily.csv`, `data/trials/kc4_pool.jsonl`, the
`presample_rejudge` rows and `data/loop_state/bg_parked.jsonl`; the figures are in section 0. The
record of the 44 fed trials is `artifacts/cl784_btc_archive_hole/fed_trials.json`.

**Simulation leg (planted run):** tests/test_cl784_cl816_data_gap_rows.py. No figure, threshold or
policy moves in this build, so no Monte Carlo. The plants ran RED on HEAD 55acf8da (6 failed,
2 passed: the two passing are the healthy twins that HEAD already satisfied). After the fix,
8 of 8 pass.

## 7. The repair D9 asks for, done from the archive's own vendor

D9's done-when reads *"November 2025 carries 30 bars from the vendor, the integrity gate passes on
the repaired series, and the runs that used the holed series are NAMED"*. Section 6's differential
put the refetch second. It is still done, because it is the row's own done-when and it is a FILL
from the same feed, not a splice:

* One public GET, 2026-12-02: `api.binance.com/api/v3/klines`, BTCUSDT, 1d, from 2025-10-31, 32
  bars. The two bars either side of the hole, 2025-10-31 and 2025-12-01, matched the archive's rows
  **byte for byte** in open, high, low, close and volume. So it is the same feed.
* The 30 new closes sit within **0.21%** (median 0.04%) of `data/cache/BTC-USD_CC_daily.csv`,
  against `fetch_crypto_universe.BTC_TOLERANCE` 0.02.
* `data/BTCUSDT_1d_full.csv` grows from 3,180 to **3,210 bars**, every spacing 86400s, CRLF kept. The
  sidecar carries a dated note and `trusted_bars` 3210. The holed bytes' sha256
  `90ff1a6361cf2d3b578f2e8fab602043da3180f5f333eb6a7046a8c3499a016a` is in the note and in
  `fed_trials.json`, so the 44 trials stay tied to the bytes they read.
* Three tests pinned the hole, and each was edited by function identity, the old figure struck:
  `test_csv_replay_adapter.py` (3180 to 3210),
  `test_trusted_bar_count.py` (SERIES and the declared-complete test, 3180 to 3210), and
  `test_series_provenance_and_alignment.py`
  `test_a_whole_run_of_missing_bars_is_reported_not_smoothed`, which now re-makes the hole in a
  copy, so what it pins is kept, and also asserts that the real file reads `(1,)`.
  Collected before and after: **69 and 69**.

**The planted run, restated.** `tests/test_cl784_cl816_data_gap_rows.py` has 9 tests. The
real-archive test now plants the archive as it stood before the repair, and a new ninth test
pins the repaired archive, 3,210 bars with 30 in 2025-11. With the three pinned files: 78
collected, 78 passed.

**Agreement:** the three legs agree for CL-784. The code leg: the check existed and was unwired.
The measured leg: one 30-bar run in the held-out quarter, 44 trials fed, no PASS on it. The
source leg: venues stay apart, so the fill is from the SAME vendor and never from the cache. They
disagree only on whether a hole should be refused or modelled. The abstract-only sources say a
model can carry a gap; the build refuses, because no model of a missing month is registered and a
fill from the same feed exists.

## 8. Dated addition, 2026-12-02 (A3): most of what the gate read is no longer in the universe

Measured after the verdict, on the live tree, read-only, against
`data/prospecting/universe_u-2026-12-02.json` (1,187 instruments):

* **The nine UNIVERSE_DEFECT symbols are already out of the universe.** AUD, BRL, MYR, SEK, THB and
  TWD.US were refused by CL-527 (F133, FIXED 2026-11-11). EUREUR, GBPGBP and USDUSD.FOREX are absent
  too. The newest park row for any of the nine is dated 2026-11-19 or earlier, while the store holds
  1,778 rows dated 2026-12-02. They are residue: PARKED rows `data_gaps.current` still returns for
  instruments the loop no longer reads. The universe door draft is WITHDRAWN.
* **13 of the 18 PURCHASE_ONLY series are residue in the same way.** Only `JPYSGD.FOREX`,
  `NZDSEK.FOREX`, `NJDCY.US`, `PHYS.US` and `PSLV.US` are in today's universe.

**What this does to R-CL816-1.** The gate's verdict stands as pre-registered: COST-A-FEED,
18 of 178. Its input was the park store as `data_gaps.current` returns it, and the
pre-registration read it that way. Re-scoring it on today's universe would change the check after
its result (R3), so the verdict is not re-scored here. The ask carries the reading beside the
verdict: **a purchase today would serve five series, not eighteen.** Whether a park for an
instrument the universe dropped should still read as an open data gap is a question about
`data_gaps.current`. It goes to amos-assistant as a CANDIDATE: no fold or count was checked against
it here, so it is not yet a confirmed defect.

**The step this note skipped (R4, step 5):** I read the park store and not the universe beside it.
