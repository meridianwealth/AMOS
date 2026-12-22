# R-CL1217-1 V2: the executing broker's own daily history as a second price witness — four steps



Cluster F14-VENDOR-FETCH-AND-TIME, hand #16, row CL-1217. Session A10, worktree wt-A10, 2026-12-14.
`research/R-F14-16-rulings-1111-1217.md` §3 recommended V0 now (built, 5bfcb4d1), V2 next and V1 parked for
Hussain's spend. This note is V2's four steps. V2 is engineering: a second source we already pay for.

## Route (R4, with file and quote)

- **The gap.** `adaptive_apex/data_vendors/witnesses.py` lists EODHD alone for equity and fx. V0 now
  declares on the Stage 1 readings: *"0 cross-checks run ... a vendor fault and a strategy result cannot
  be told apart"*.
- **Step 2, the docstring of the second source.** `adaptive_apex/runtime/broker_bars.py` reads Kraken's
  own OHLC and IBKR's own history, but only for LIVE decisions. It REFUSES delayed data: *"IBKR serves US
  shares delayed on this account ... a delayed bar read as live would put the decision minutes late."*
  For a SETTLED past daily close, delay is irrelevant. So V2 needs a different reading rule, which the
  live reader deliberately lacks.
- **Step 5, the store.** `data/loop_state/bar_ticks.jsonl`, the live bar loop's record of each broker
  close: measured 2026-12-14, 612 rows, every one a heartbeat with 0 holders. **No broker close has ever
  been stored**, so no cross-check could have run on our stores.

## 1. Step 1 — the question measured on our stores, and the options broken alone

**Measured 2026-12-14** (derived from data). The live EODHD `<SYM>_CC_daily.csv` caches, against Kraken's
public daily OHLC. Kraken's last, uncommitted candle is dropped. This was one read-only public call per
pair, with no key and no account, and nothing was written.

| Leg | Days compared | Median |diff| | p95 | Max | Days over 100 bp |
|---|---|---|---|---|---|
| BTC-USD.CC | 720 (2024-12-24 to 2026-12-13) | 1.6 bp | 7.6 bp | 36 bp | 0 |
| ETH-USD.CC | 720 | 2.1 bp | 10.0 bp | 42 bp | 0 |
| SOL-USD.CC | 720 | 3.9 bp | 17.9 bp | 65 bp | 0 |
| XRP-USD.CC | 720 | 3.9 bp | 16.9 bp | 65 bp | 0 |
| LTC-USD.CC | 720 | 4.6 bp | 21.5 bp | 135 bp | 1 (2025-10-10: EODHD 96.627, Kraken 97.95) |

**What this measures, and what it does not.**
- The first cross-check the estate has run on crypto closes. The two witnesses agree to a few bp, and the
  disagreement grows as liquidity falls (BTC least, LTC most).
- The one day over 100 bp is 2025-10-10, a day of extreme crypto volatility. A composite against a single
  venue can genuinely part on such a day, so a large difference is not by itself a vendor fault. That is
  the design problem a tolerance must answer.
- **Not measured:**
  - IBKR (it needs the gateway session; the 29 `.US` legs, ISUS/`.LSE` and any FX routed there);
  - forex;
  - intraday.

**The options, each broken alone:**

| Option | What it does | Where it breaks |
|---|---|---|
| V2a, a flat tolerance | flag a leg-day whose two closes differ by more than a fixed bp | a NEW NUMBER in a decision path if anything acts on the flag; any one figure over-flags LTC or under-flags BTC (median 1.6 against 4.6 bp) |
| V2b, a per-leg tolerance derived from the leg's own history | flag a day outside the leg's own measured spread, such as p99.9 over the trailing year | needs history per leg (we hold 720 days for crypto, none for IBKR). It is derived from data, but it flags real dislocations (2025-10-10) as well as vendor faults |
| V2c, record only | store both closes per leg-day and the difference; flag nothing; the Stage 1 reading's declaration counts the cross-checks run and their spread | detects nothing by itself, but turns V0's "0 cross-checks run" into a measured count and spread, and is the store any later tolerance is derived from |

**Next (step 2):** research on composite-against-venue price differences and on vendor-error detection by
a second source (Rossi 2011 is already graded in R-F14-16). Then the IBKR settled-daily reading rule.

## 2. Step 2 — research at each break, graded

Run 2026-12-14 by a research leg. **Peer-reviewed rows were read at ABSTRACT depth**, or abstract plus
the authors' own summary; every full text returned 403 or 405, or would not extract. That is stated, and
no figure below is leaned on beyond its quote.

| Grade | Source (what it sells) | Quote (read) | Bears on |
|---|---|---|---|
| A | Makarov and Schoar (2020), "Trading and arbitrage in cryptocurrency markets", JFE 135(2):293-319 (dspace.mit.edu/handle/1721.1/130495; authors' summary at corpgov.law.harvard.edu, 2019-09-21) | *"the price deviations between exchanges in the same country typically do not exceed 1%, on average."* and *"Price deviations across countries co-move and open up in times of large bitcoin appreciation."* | legitimate cross-venue gaps are far wider than our measured 1.6-4.6 bp medians, and they widen under stress (cf. LTC 2025-10-10). Scope: BTC, 2017-2018, venue against venue |
| A | Schwenkler, Shah and Yang, "Aggregate Confusion in Crypto Market Data", Management Science, DOI 10.1287/mnsc.2025.00611. Abstract via an indexer | *"We document pervasive mislabeling, identifier instability, and large cross-provider discrepancies"* | composite vendors disagree among themselves, so a fixed tolerance would read legitimate composite differences as faults |
| A | Ince and Porter (2006), J. Financial Research 29(4):463-479, DOI 10.1111/j.1475-6803.2006.00189.x (https://doi.org/10.1111/j.1475-6803.2006.00189.x; listing https://ideas.repec.org/a/bla/jfnres/v29y2006i4p463-479.html). Abstract | *"naive use of TDS data can have a large impact on economic inferences."* | vendor errors are found by a second database. No tolerance given |
| B | NYSE, "NYSE Arca official closing price calculation" (https://nyse.com/data-insights/product-innovation-nyse-arca-official-closing-price-calculation; methodology PDF https://www.nyse.com/publicdocs/nyse/markets/nyse-arca/NYSE_Arca_Official_Closing_Price_Calculation.pdf). NYSE sells market data | without closing trades, *"the consolidated last sale value will not reflect current market pricing"*; thin ETP close-to-NAV gap *"from 60 basis points to 10.6"* | for equities and ETPs, the official close and the last trade differ BY DESIGN, most on thin names. A vendor close and a broker close can disagree legitimately. Scope: US Arca; LSE not covered |
| B | CF Benchmarks, "Implementation change to the Potentially Erroneous Data Parameter for all CME CF Real Time Indices" (2020; https://blog.cfbenchmarks.com/implementation-change-to-the-potentially-erroneous-data-parameter-for-all-cme-cf-real-time-indices/). CF sells benchmark indices | an excluded exchange *"must exhibit an orderbook mid-price that is deviated by less than 50% of the Potentially Erroneous Data Parameter"* from *"the median of the other valid constituent exchanges"* | practice flags deviation from a cross-venue MEDIAN with hysteresis. The parameter's value was not published on the page |
| C | **Contrary.** CoinAPI, "Why CoinAPI OHLCV data looks different from exchanges" (https://www.coinapi.io/learn/academy/tutorials/why-coinapi-ohlcv-data-looks-different-from-exchanges). CoinAPI sells crypto data | differences are *"slight"*, *"especially"* in *"fast-moving or low-liquidity markets"* | not leaned on |

**Unsourced, stated:** a second source sharing the first's upstream errors. No opened source measures it.
Working paper: Rossi (2011), MPRA 38303 (abstract), *"We show the benefits and need for a supplementary
data source."* Not peer-reviewed, so not graded A.

**At each step-1 break:**
- **V2a** (a flat tolerance) is argued against by Makarov and Schoar, Schwenkler et al. and NYSE: a
  legitimate gap varies by venue, liquidity, stress and close definition.
- **V2b** (a per-leg statistical bound) is shaped by practice (CF Benchmarks, against a median). But no
  source gives a validated daily bound, so a bound fitted on our 720 days is **E: pre-register it as an
  experiment** once the store holds enough leg-days.
- **V2c** (record only) is the one option no source argues against. It produces the store any later bound
  is fitted on.

## 3. Step 3 — the recommendation, refined from steps 1 and 2

### Recommend V2c, record only, for the Kraken-routed legs now; IBKR stated open. PROVISIONAL

**What it does.**
1. **A pure cross-check** (new `adaptive_apex/data_vendors/witness_cross.py`). For a leg and a settled UTC
   day, it takes the vendor's daily close and the executing broker's close of the same day and returns
   both, the difference in bp, and the sources. It refuses by name a day the broker has not settled: the
   broker's last, uncommitted candle, or a day not yet past by the caller's `now`. **It flags nothing.**
2. **An append-only store**, `data/tester/witness_cross.jsonl`: one row per (leg, day), first write wins,
   so a later vendor restatement is a new fact, never an overwrite.
3. **A daily step inside the tester's own cycle**, beside `bar_refresh.refresh_due` in
   `scripts/loop_tester.py`. It runs for the paper book's Kraken-routed `.CC` legs, reading Kraken's public
   daily OHLC: read-only, no key, no account, one call per leg per day. A failed read is recorded as
   FAILED with its reason, never as zero. No new loop, no new schedule.
4. **V0's declaration reads the store.** `witnesses.book_declaration` replaces "0 cross-checks run" with
   the measured count and spread: *"N leg-days cross-checked against the broker (Kraken: median x bp,
   max y bp); equity and fx 0"*. That moves V0 from a declaration to a measurement on the legs it covers.

**What it does that the check does not require.** It builds the store any later tolerance (V2b, grade E)
is fitted on. It keeps both closes, so a vendor restatement is visible against the first sighting. And
it puts the cross-check on the reading Hussain sees, not only in a file.

**Why not a flag.** Step 2 found no validated daily tolerance. Composite against venue differs
legitimately, by liquidity, stress and close definition. Any threshold acted on would be a new number in
a decision path (FIX_DRILL step 6), and our 720 days gave one >100 bp day that a flag would have raised
on a genuine dislocation.

**Stated limits.**
- IBKR is NOT covered: the 29 `.US` legs, ISUS/`.LSE` and any IBKR FX. It needs a settled-daily reading
  rule through the gateway that accepts delayed data for a past close, which `broker_bars` refuses for
  live use. That is the next engineering step, stated as open.
- Record only: a vendor fault is visible in the store and the declaration's max, but nothing acts on it.
- A shared upstream error is not detectable by two sources that share it (unsourced, stated in step 2).

**Rejected options:**
- V2a: argued against by every step-2 source.
- V2b: E, pre-registered later on V2c's store.

## 4. Step 4 — no figure moves; the planted run is the simulation leg (pre-registered before the build)

V2c flags nothing and sets no threshold, so it needs no Monte Carlo. The planted run, written before the
build and run on HEAD first, with Kraken stubbed:
- **P1.** A settled day writes one row with both closes and the bp difference.
- **P2.** The broker's last, uncommitted candle, or a day not yet past `now`, writes no row; the read
  names the reason.
- **P3.** A second write for the same (leg, day) keeps the first row (first write wins), and a differing
  vendor close is recorded as a new restatement fact.
- **P4.** A failed broker read writes FAILED with its reason, never a zero difference.
- **P5.** `book_declaration` reads the store's count and spread.
- **Twin T1.** An empty store reads "0 cross-checks run", as V0 does today.
- **Twin T2.** A non-Kraken leg (`.US`) is skipped and named "IBKR settled-daily reader not built".

**Decision rule (fixed now).** Build V2c if P1-P5 are RED on HEAD and every P and T is GREEN on the build.

## 5. Step 4 — results, against the pre-registration at 22a8a6e8

`tests/test_cl1217_v2_witness_cross.py` was written after the pre-registration and before the build. A
wiring plant was added once the build placed the step: the tester cycle runs the cross-check, guarded,
before the stations.

| Node | On HEAD 22a8a6e8 | On the build |
|---|---|---|
| P1 a settled day writes both closes and the bp difference | RED (no module) | GREEN |
| P2 the uncommitted candle and an unpassed day write no row | RED | GREEN |
| P3 first write wins, and a differing vendor close is `VENDOR_RESTATED` | RED | GREEN |
| P4 a failed read is `FAILED` with its reason, with no difference | RED | GREEN |
| P5 the declaration reads the store's count and spread | RED | GREEN |
| T1 an empty store reads "0 cross-checks run" | RED (no `root` argument) | GREEN |
| T2 a `.US` leg is `SKIPPED`, "IBKR settled-daily reader not built" | RED | GREEN |
| wiring: `loop_tester.one_cycle` runs it before the stations | RED | GREEN |

**One fixture was corrected before the build was accepted, and it is stated.** P5's world first left out
the current-day candle, so the module dropped 2026-12-13 as Kraken's uncommitted last entry and counted
2 leg-days, not 3. That is the module's rule working. The fixture gained the current candle, which a real
answer always carries. No assertion, criterion or count was changed (R3).

**VERDICT by the rule fixed at 22a8a6e8: BUILD V2c.**

**Live smoke, read-only** (2026-12-14, nothing written): the book's 46 daily legs hold one Kraken-routed
leg, BTC-USD.CC. It has 720 days crossed, and the latest settled day, 2026-12-13, differs by 3.2 bp. So the
first tester cycle after adoption records 720 first sightings for that leg.

**Simulation leg (planted run):** tests/test_cl1217_v2_witness_cross.py

## Gap (R3), Differential, Classification, Pre-mortem

- **Gap.** Missing: any second witness on a paper-book price. Today the declaration can only say
  "0 cross-checks", and no broker close is stored anywhere.
- **Differential.**
  - K1 is "no second source exists". It is refuted: Kraken's public OHLC is a second source we already
    use for live decisions.
  - K2 is "a source exists but nothing reads it for daily". It is confirmed: `broker_bars` serves sub-day
    live bars only, and its tick store is empty.
- **Classification.** Not a kept kind. It records only and changes no decision, no order and no number.
  It adds one public read-only call per Kraken leg per tester cycle.
- **Pre-mortem.** Assume this failed in a month. Why?
  - Kraken changes its OHLC shape: the read then fails as FAILED, named, never zero.
  - The store grows by one row per leg per day: small.
  - Someone reads the max as a fault flag: the declaration says "recorded only, nothing flagged".
  - The book's only Kraken leg leaves: the declaration falls back to V0's sentence.

## Reconciliation

- **Code.** `broker_bars` is the live reader. It refuses delayed data, so it serves no settled daily
  close, and nothing stored one.
- **Vault.** CL-1217 asks for a second witness, with V1 as his spend.
- **Research.** Composite and venue closes differ legitimately (Makarov and Schoar 2020; Schwenkler et
  al.; NYSE), and no validated daily tolerance exists.
- **Where they disagree.** The row reads one vendor as an unmitigated fault. The research says a second
  witness's difference is not, by itself, a fault. So this build records and does not flag.

**Agreement:** the store measurement (720 days at 1.6-4.6 bp medians), the research and the planted run
agree that a broker close is a usable second witness for the Kraken legs, and that its difference must
be recorded rather than read as a fault without a fitted bound. They disagree on coverage: the run covers
one book leg of 46, and the IBKR legs remain uncovered.

**Found by the focused set (S1), fixed before landing.** `tests/test_cl831_cycle_stations_stubbed.py` went
red on two nodes: the new timed station `witness_cross` had no entry in `tests/tester_cycle_stubs.py`
`STATIONS`. That table is the mechanism by which every test that drives `one_cycle` stubs each station, so
without the entry a cycle test would have read Kraken over the network. The station was registered there;
the census test was not changed.

**Focused set, recorded (S2).** First run on the build: 731 collected, 729 passed, 2 failed (the two CL-831 census nodes above). After the STATIONS entry, the full focused rerun was killed by the host for low memory on 2026-12-14 (not a test result) and was not restarted. The delta set over the changed test surface was run on 2026-12-18 instead: the two CL-1217 test files and every test importing tests/tester_cycle_stubs.py (test_cl557_tester_bar_refresh, test_cl831_cycle_stations_stubbed, test_f132_station_timing): 39 collected, 39 passed. The nightly promotion carries the full-suite proof.

## 6. Step 4 — pre-registration, round 2: flag arms against record-only on the crossed history (2026-12-18)

**Why a round 2.** The round-1 pre-registration (22a8a6e8) landed in the same commit as step 3 and named no
gate: `tools/ask_readiness.py` reads it NOT READY (O1, G1). The build it scored stands at 4f1eff47. Round 2
tests the one claim of step 3 the planted run did not test, *"Why not a flag"*: that no flat or
history-derived tolerance separates a vendor fault from a legitimate composite-against-venue gap on our
own crossed history. It is pre-registered here, before its gate exists.

**Gate:** `scripts/mc_cl1217_v2_flag.py`, committed alone after this section. Record:
`artifacts/gate/mc_cl1217_v2_flag/run1.json`, with the inputs it read (each vendor cache's sha256 and the
Kraken pull as fetched) so it can be re-run from the record.

**Inputs (derived from data).** The five EODHD `<SYM>_CC_daily.csv` caches step 1 measured (BTC, ETH,
SOL, XRP, LTC), read-only from the live root, crossed against one public Kraken daily pull per pair by
`witness_cross.kraken_settled` and `witness_cross.cross`, the shipped path. The last 720 crossed days per
leg; days 1-365 are history only, days 366-720 are the evaluation days (about 355 per leg).

**Arms.**
- **C (built):** record only. Flags nothing.
- **A25, A50, A100:** flag a leg-day with |diff| above 25, 50 or 100 bp. Chosen a priori: 25 bp is about
  the highest step-1 p95 (LTC 21.5 bp), 100 bp is the lower edge of Makarov and Schoar's 1% legitimate
  cross-venue gap, 50 bp lies between.
- **B:** flag a leg-day whose |diff| exceeds the largest |diff| of that leg's previous 365 crossed days
  (derived from data; the 365-day window chosen a priori, one year, as step 1's V2b).

**Plants.** Per seed, 400 vendor faults: a uniformly drawn (leg, evaluation day), its vendor close
multiplied by 1 + s·e, s = ±1 at random, e in {50, 100, 200, 500} bp, 100 plants per size. Sizes chosen a
priori to span the largest legitimate gap step 1 measured (135 bp, LTC 2025-10-10). A plant replaces the
day's close; the B arm's history uses the unplanted series.

**Measured per arm:** false flags = flags on the unplanted evaluation leg-days; detection = share of plants
flagged, per size.

**Decision rule (fixed now).**
- **KEEP V2c record-only** unless some flag arm has ZERO false flags over every evaluation leg-day AND
  detects at least 95% of the 200 bp plants, in BOTH seeds.
- If such an arm exists, it is REPORTED as a candidate tolerance for a separate ruling: a flag acted on
  is a new number in a decision path (FIX_DRILL step 6), so it is never built in this hand. V2c stands
  either way; the verdict decides whether a candidate goes to Hussain.
- **Seeds:** 1217 and 91217, chosen a priori; the verdict must agree across them, else it reads
  INCONCLUSIVE and V2c stands with that stated.
- **Scenario coverage, checked after:** step 2's scenarios are stress widening (in the history:
  LTC 2025-10-10) and composite disagreement (every leg). Restatement and a shared upstream error are not
  simulated, which is stated.

## 7. Step 4 — results, round 2, against the pre-registration at af5a77b4 (2026-12-18)

Gate `scripts/mc_cl1217_v2_flag.py`, committed alone at 64440298 and not edited after. Run once on the live
caches with seeds 1217 and 91217; record `artifacts/gate/mc_cl1217_v2_flag/run1.json`, which holds each
cache's sha256 and the Kraken pull as read. 5 legs, 355 evaluation days each: 1,775 legitimate leg-days.

| Arm | False flags (both seeds) | Detect 50 bp | 100 bp | 200 bp | 500 bp |
|---|---|---|---|---|---|
| C, record only (built) | 0 | 0 | 0 | 0 | 0 |
| A25 | 9 | 1.00 / 0.99 | 1.00 | 1.00 | 1.00 |
| A50 | 0 | 0.49 / 0.49 | 1.00 | 1.00 | 1.00 |
| A100 | 0 | 0.00 | 0.41 / 0.45 | 1.00 | 1.00 |
| B, trailing 365-day max | 4 | 0.67 | 0.89 / 0.85 | 1.00 | 1.00 |

**VERDICT by the rule fixed at af5a77b4: KEEP V2c; CANDIDATE for a ruling: A50 and A100** (zero false flags
and 200 bp detection of 1.00, in both seeds; the seeds agree).

**Scenario coverage, checked after as pre-registered.** The evaluation year (2025-12-24 to 2026-12-13) holds
no stress day. The one step-2 stress scenario on our history, LTC 2025-10-10 at 135 bp, sits in the
365-day history window, so neither candidate was scored on it. Read against step 1's full 720 days:
A100 would have flagged that legitimate day (135 bp), and A50 would also have flagged the SOL and XRP
maxima (65 bp each). So each candidate's zero false flags holds on a calm year only. Makarov and Schoar's
widening under stress is the case it does not cover. Restatement and a shared upstream error were not
simulated, as stated.

**What this changes.** The build does not change: V2c records only. Step 3's *"Why not a flag"* was too
strong. On a calm year a flat 50 or 100 bp bound separates a 200 bp vendor fault from every legitimate
gap. It fails on a stress day. Whether to act on such a bound is a new number in a decision path, so it is
Hussain's. It goes to him as a candidate with this caveat, alongside V2b's E grade, and is not built.

**Agreement (round 2):** the gate agrees with step 2 that a fixed bound breaks under stress. It disagrees
with step 3's claim that no bound separates faults on calm days.

## 8. Dated note, 2026-12-22 (A10): section 2's sources under addendum 1833 (full text only)

Section 2 says its peer-reviewed rows were read *"at ABSTRACT depth"*, and the re-fetch record lists all six
rows as UNFETCHABLE or SUMMARY-ONLY. Under Hussain's rule of 2026-12-22 (ledger addendum 1833) a source counts
only on its full text. **What was done:** A10 downloaded each open source raw and read it in full (HTML stripped
of tags, PDFs extracted with pypdf 6.16.1). It checked every quote in section 2 as a substring of that text,
after normalising whitespace and curly quotes. The files stay in the session scratchpad and are not committed.
They are cited by sha256 prefix.

| Row | Read in full | sha256 prefix | Quote check |
|---|---|---|---|
| NYSE (B) | the page, https://nyse.com/data-insights/product-innovation-nyse-arca-official-closing-price-calculation, and the methodology PDF, https://www.nyse.com/publicdocs/nyse/markets/nyse-arca/NYSE_Arca_Official_Closing_Price_Calculation.pdf (3 pages) | page 9be163893e22, PDF 8e61a2ed3e9a | *"the consolidated last sale value will not reflect current market pricing"*: verbatim in both. **The second quote is corrected below** |
| CF Benchmarks (B) | the blog page is now 404 at its URL. Read in full from the Internet Archive capture https://web.archive.org/web/20221128092257/https://blog.cfbenchmarks.com/implementation-change-to-the-potentially-erroneous-data-parameter-for-all-cme-cf-real-time-indices/ (dated "Sep 7, 2020") | 01d74d70a423 | both quotes verbatim |
| CoinAPI (C, contrary) | https://www.coinapi.io/learn/academy/tutorials/why-coinapi-ohlcv-data-looks-different-from-exchanges | 8e81f25a0810 | verbatim in context: *"this leads to slight differences in ohlcv values, especially for fast-moving or low-liquidity markets."* |
| Rossi 2011 (working paper, section 2's "Unsourced" paragraph) | MPRA 38303, https://mpra.ub.uni-muenchen.de/38303/1/MPRA_paper_38303.pdf (40 pages) | 0ce1dc6f486c | *"We show the benefits and need for a supplementary data source"*: verbatim. Still not peer-reviewed, so still not graded A |

**Correction, NYSE.** Section 2 has the close-to-NAV gap as *"from 60 basis points to 10.6"* and reads it as
the official close and the last trade differing by design. The full text reads: "For ETPs trading under 10,000
shares per day, the median difference between the AOCP and NAV decreased from 60 basis points previously to
10.6 basis points using the new logic."
- So the figure is an official-close-versus-NAV improvement from NYSE's new closing logic. It is not a gap
  between the close and the last trade.
- The design point rests on the first quote alone: without closing trades, the consolidated last sale does not
  reflect current pricing.
- The second quote is struck as a basis for "differ by design", and is kept only as context on thin ETPs.

**NOT USED until read in full.** Each DOI below was checked on Crossref on 2026-12-22, and none was taken from
memory:
- **Makarov and Schoar**, "Trading and arbitrage in cryptocurrency markets", Journal of Financial Economics
  135(2):293-319, 2020, DOI 10.1016/j.jfineco.2019.07.001. Not reachable here: dspace.mit.edu/handle/1721.1/130495
  serves a human-verification wall, and the NBER working-paper PDF (w24567) returns 403. **Asked of
  amos-assistant.**
- **Schwenkler, Shah and Yang**, "Aggregate Confusion in Crypto Market Data", Management Science, published
  online 2026-08-06, DOI 10.1287/mnsc.2025.00611. Publisher-paywalled, and no open copy was found. **Asked of
  amos-assistant.**
- **Ince and Porter**, "Individual Equity Return Data from Thomson Datastream: Handle with Care!", Journal of
  Financial Research 29(4):463-479, 2006, DOI 10.1111/j.1475-6803.2006.00189.x. Already on Hussain's request
  list (amos-assistant).

**Does anything move? No.**
- Step 3's recommendation V2c (record only) rests on step 1's measurement on our stores and on the round-2 gate
  (sections 6-7). Section 2 itself says V2c *"is the one option no source argues against"*.
- With the three peer-reviewed rows NOT USED, the case against V2a (a flat tolerance) rests on three things:
  - step 1's own measurement (the LTC 2025-10-10 stress day);
  - round 2's gate: A25's 9 false flags, and A50 and A100 missing small faults;
  - NYSE's first quote (B).
  It no longer rests on Makarov and Schoar or Schwenkler et al. That is weaker literature support, and the
  verdict is unchanged, because the gate's own results carry it.
- V2b's grade E (pre-register before fitting) is unchanged.
