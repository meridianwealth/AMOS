# R-CL1217-1 V2: the executing broker's own daily history as a second price witness — four steps

**Four-step: step 2 of 4**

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
| A | Ince and Porter (2006), J. Financial Research 29(4):463-479. Abstract | *"naive use of TDS data can have a large impact on economic inferences."* | vendor errors are found by a second database. No tolerance given |
| B | NYSE, "NYSE Arca official closing price calculation" (nyse.com/data-insights/...). NYSE sells market data | without closing trades, *"the consolidated last sale value will not reflect current market pricing"*; thin ETP close-to-NAV gap *"from 60 basis points to 10.6"* | for equities and ETPs, the official close and the last trade differ BY DESIGN, most on thin names. A vendor close and a broker close can disagree legitimately. Scope: US Arca; LSE not covered |
| B | CF Benchmarks, "Implementation change to the Potentially Erroneous Data Parameter" (2020-09-07). CF sells benchmark indices | an excluded exchange *"must exhibit an orderbook mid-price that is deviated by less than 50% of the Potentially Erroneous Data Parameter"* from *"the median of the other valid constituent exchanges"* | practice flags deviation from a cross-venue MEDIAN with hysteresis. The parameter's value was not published on the page |
| C | **Contrary.** CoinAPI, "Why CoinAPI OHLCV data looks different from exchanges". CoinAPI sells crypto data | differences are *"slight"*, *"especially"* in *"fast-moving or low-liquidity markets"* | not leaned on |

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
