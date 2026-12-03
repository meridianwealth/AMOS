# R-CL984 — one daily cache file, two price fields, last writer wins

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-984 (K05,
logged by A2, vault 082a273b; no ruling needed by the row). Put ahead of CL-967 by amos-assistant:
*"it moves judged figures today"*. Written as the work goes.

**Four-step: step 1 of 4**

## 1. Route (R4)

**The claim** (CL-984): the same `<stem>_daily.csv` is written alternately with `adjusted_close`
and raw `close`; last writer wins; nothing refuses a field change between vintages.

- FILE `adaptive_apex/data_vendors/market_data.py`, `get_daily`. QUOTES: `field =
  spec.get("field") or default_field(symbol)`, then `path = CACHE / f"{safe}_daily.csv"`. The
  cache key carries the symbol and not the field, so a cache HIT returns whatever field the last
  writer stored, and a refresh with the other field overwrites it.
- `default_field`'s own docstring: *"`adjusted_close` for `.US`, else `close`."* The creation
  path's universe entries name the field explicitly and everywhere:
  `prospecting/catalogue_discovery.py` (`"field": "adjusted_close"`, two sites) and
  `prospecting/creation_universe_sync.py` (two sites). Readers that pass a spec without a field
  read the default: `t1_paper_run`, `t0_parity_run`, `replay_decisions`, `emission`, the aux
  feeds, `holder_restatement` and others (a grep of `get_daily(` callers, 2026-11-20).

**Clause (a):** two owners disagree on the field for every NON-US symbol. For a `.US` symbol both
say `adjusted_close`; for every other symbol the creation path says `adjusted_close` and the
default says `close`. The files that alternate are exactly the non-US ones.

## 2. Measured on our stores

Measured 2026-11-20, read only, on the live tree's vintage ledgers (through
`market_data.read_vintages`, EODHD rows observed from 2026-11-01): **15 daily cache files changed
field between consecutive publishes**, every one of them non-US: 005930.KO (5 changes), 009150.KO
(5), 1308.HK (3), ABBN.SW (13), AI.PA (11), ASML.AS (13), BHP.AU (1), CHFSGD.FOREX (1), CHFZAR.FOREX
(1), DOL.TO (2), DPLM.LSE (7), IMO.TO (2), PME.AU (3), STN.TO (4), TIH.TO (4). Eleven now hold
`close`, four `adjusted_close`. No `.US` file alternated.

## 3. The options, to be broken alone in this step's continuation

- **(a) The field in the cache key**: a second file for the non-default field, so each reader
  gets the field it names and nothing is overwritten. Must be broken against every reader that
  LOCATES "the file the creation loop read" by stem (the judged row's `data.source`, the
  holder-restatement anchors, the held book, the vintage ledger keyed by file name): moving the
  creation loop's non-US series to a new file would change what those readers find.
- **(b) A field change is a cache MISS** (the sidecar's `field` compared on read): each reader
  gets its field, but two readers alternating refetch on every read (vendor calls) and the file
  keeps flipping.
- **(c) One field per symbol, everywhere**: make the creation path and the default agree. This
  decides WHICH series a non-US strategy is judged on and traded on, a question about judged
  figures that this row cannot settle alone; the stage that judged on `adjusted_close` and the
  stages that step on `close` would then read the same series.

Not yet measured: how far apart the two fields are on the 15 symbols, and which of the three live
R-CL814-2 verdicts the row names read which vintage. Both are needed before a choice.

## 4. Measured: how far apart the two fields are

Measured 2026-11-20 by `research/measure_cl984_field_gap.py` (one vendor read per symbol,
2016-01-01 to 2026-11-19; record: the CL-984 field-gap run file under the artifacts folder).
Daily returns of raw `close` against `adjusted_close`:

| Symbol | Correlation | Annual return gap | Largest one-day gap | Adjusted/close at the first bar |
|---|---|---|---|---|
| 005930.KO | 0.768 | 11.4% | **96%** (a split in raw close) | 0.016 |
| DOL.TO | 0.748 | 6.7% | **69%** (a split in raw close) | 0.321 |
| 1308.HK | 0.987 | 9.0% | 10.4% | 0.373 |
| AI.PA | 0.949 | 6.2% | 9.2% | 0.492 |
| BHP.AU | 0.986 | 6.3% | 6.8% | 0.498 |
| ABBN.SW | 0.991 | 3.3% | 4.5% | 0.692 |
| IMO.TO, STN.TO, TIH.TO, DPLM.LSE | 0.999 to 0.9996 | 1.3% to 2.4% | under 1.5% | 0.77 to 0.87 |
| 009150.KO, ASML.AS, PME.AU | 0.9997 to 1.0 | 0.5% to 1.0% | under 1.7% | 0.90 to 0.95 |
| CHFSGD.FOREX, CHFZAR.FOREX | 1.0 | 0 | 0 | 1.0 (the fields are identical) |

**Reading.** For an equity outside the US, raw `close` is not a returns series: it carries
unadjusted splits (005930.KO's 50-for-1 shows as a one-day move of 96%; `_split_adjusted` repairs a
split only where a split record confirms it) and drops every dividend (up to 11.4% of return a
year). So which field a reader got depends on which reader wrote last, and the difference is large
enough to move a judged figure, which is the row's own claim. For FX the two fields are the same
series and the alternation is harmless.

**What this means for the options.** (c), one field per symbol, is a question of WHICH series a
non-US strategy is judged and stepped on, and the measurement says it is not a small one; it
bears on judged figures (R-CL814-2's verdicts read a raw-close vintage on three live passes, per
the row). (a), the field in the cache key, stops the overwrite without deciding that question.
The next acts are to break (a) and (b) alone against the stem-locating readers, and to bring (c)
to amos-assistant.

## 5. Step 1, continued — option (a) broken alone against the readers that locate a file by name

Read in the code, 2026-11-20 (a grep of `_daily.csv` across the library and scripts, tests and
gates excluded). Readers that open `<stem>_daily.csv` BY NAME, passing no field:
`series/presample.py` (two sites), `series/adjusted_source.py`, `series/cache_provenance.py`
(`CANDIDATE_SUFFIXES`), `series/series_clock.py` and `series/seam_repair.py` (the FX USD legs),
`data_vendors/split_records.py`, `data_vendors/fetch_memory.cache_answers`,
`health/watcher.py`, `health/forward_separation.py`, `prospecting/emission.py`, the family scope's
members through `ScopeContext` (named by `governance/cache_reader_census.py`), and the judged row's
`data.source`, which names the file the creation loop served from.

**Break a-1, it does not separate from (c).** Giving the non-default field its own file means
deciding which field the PLAIN name `<stem>_daily.csv` holds, and every reader above then reads
that field for every non-US symbol. If the plain name keeps `close` (the default), the readers
that want an adjusted series (`adjusted_source`, the held book's adjusted reader, the presample
block that must be the same quantity as the series it precedes) read raw closes with splits and
no dividends; if it holds `adjusted_close`, every forward-stage reader's series changes. Either
way (a) IS the choice (c) asks Hussain to make. So (a) is not built as engineering.

**What remains buildable without deciding (c): (b), a field change is a cache MISS for a caller
that NAMES its field.** A reader that passes a field (the creation path does) is never served
the other field from the cache; it re-fetches its own. Measured cost: the 15 alternating files
changed field 1 to 13 times in twenty days, so at most a few extra vendor requests a day. It does
not stop the file from flipping and does not decide what a reader that names no field reads;
that is (c), stated in the ask.

## 6. Differential (2026-11-29, session A11)

- **(G1) The vendor returns the wrong field.** Refuted by section 4: the two fields differ in the
  way the vendor documents (source 2 below), and each file's sidecar names the field it was
  written with.
- **(G2) Two readers name different fields for one symbol and the cache cannot tell them apart.**
  Confirmed in the code: `get_daily` keys `<safe>_daily.csv` by symbol alone and, on HEAD, serves
  any existing file to any caller (`if path.exists() and not refresh:`), whatever field the
  caller passed. The creation path names `adjusted_close` (`prospecting/catalogue_discovery.py`
  lines 462 and 488, `prospecting/creation_universe_sync.py` lines 68 and 75); the default
  field outside the US is `close`.
- **(G3) The default field is wrong.** Not separable here: that is option (c), a choice of which
  series a non-US strategy is judged on, and it goes to Hussain as an ask.

## 7. Gap

**Missing:** a check, on reading the cache, that the file holds the field the caller asked for.
Today a caller that names `adjusted_close` is served raw closes whenever a no-field reader wrote
last, with no error and no mark: up to a 96% one-day gap and 11.4% of annual return (section 4).

**Built:** `market_data._field_changed` and its use in `get_daily`. A caller that NAMES a field
and finds a file whose sidecar names a DIFFERENT field gets a cache MISS. It re-fetches its own
field and publishes it through the existing single write site. The sidecar is read through
`durable_replace.read_shared_text` (CL-351). A file with no sidecar, or no `field` in it, is not
judged here. A caller that names no field is unchanged: what it reads is option (c).

**What it does that the row's check does not require:** it protects EVERY caller that names a
field, through any path (library, research, tester, loop), not just the three R-CL814-2
verdicts the row names. It also reads the mark the writer already writes, so it needs no new
field, no new file and no list of bad symbols.

## 8. Classification

Not money, a venue order, the universe or compliance; not an amendment; not an append-only
rewrite; no new number in a decision path. The only external act is the vendor fetch the cache
already makes. Engineering. It does not decide (c), which goes as an ask (the assistant's
routing of 2026-11-20).

## 9. Pre-mortem

Assume it failed in a month. (1) *Two readers that name different fields thrash the vendor:*
the 15 alternating files changed field 1 to 13 times in twenty days (section 2), so at most a
few extra requests a day against 100,000. A caller that names no field never triggers a miss.
(2) *A test fixture writes one field and names the other, so it now asks the network:* the
fixtures that write a daily `field` (tests/test_f57_isus_research_proxy.py,
tests/test_cl557_tester_bar_refresh.py, tests/test_cl279_money_path_source.py) are in the
focused set. (3) *A refetch fails and the reader gets nothing where it used to get the other
field:* the miss path is the existing fetch path, with its existing errors. Serving the wrong
series silently is the defect, so failing loudly is the intended trade. (4) *The file keeps
flipping:* stated, not fixed. Only (c) settles that.

## 10. Research, graded

| Grade | # | Source (and, for a B, what its publisher sells) | What it says | Bears on |
|---|---|---|---|---|
| B | 1 | IETF RFC 9111, HTTP Caching, section 4.1, rfc-editor.org/rfc/rfc9111.html (a standards document; it sells nothing, graded as primary documentation, as R-CL963 graded pandas) | the cache *"MUST NOT use that stored response without revalidation unless"* *"all the presented request header fields nominated by that Vary field value match those fields in the original request"* | the settled rule for a cache keyed coarser than the request: a stored answer is reused only when the request's selecting fields match, otherwise it is a miss. That is option (b) |
| B | 2 | EODHD, End-of-Day Historical Stock Market Data API, eodhd.com/financial-apis/api-for-historical-data-and-volumes (EODHD sells the data) | `adjusted_close`: *"Closing price adjusted for both splits and dividends"*; `close`: *"Closing price, as traded — not adjusted"* | the two fields are different quantities by the vendor's own definition, as section 4 measured |
| B | 2' | **Contrary**, same page, under "Raw, Split-Adjusted and Fully Adjusted Prices": the raw fields are *"the prices as they printed on the tape that day, with no adjustment for anything."* | raw close is the true traded price, so a reader that wants it (fill prices) is right to ask for it | argues against settling CL-984 by making every reader take `adjusted_close`. Neither field can be dropped, which is why (b) serves both and leaves (c) to the ask |

No source arguing against miss-on-mismatch as a cache rule was found. The cost argued against it
is the refetch, measured in section 9. Not used: anything on vendor caching beyond these two.

## 11. Reconciliation, simulation and break test

**Code** serves any cached field to any caller. **Vault** (the row, door ca36d8d0) says the file
alternates and three live verdicts read a raw-close vintage. **Research** says the fields are
different quantities and a cache keyed coarser than the request must miss on mismatch. They
disagree only in the code, which assumed one field per symbol: an unbuilt intent from before the
creation path named `adjusted_close` for every symbol. No figure, threshold or policy moves, so no
Monte Carlo is owed. The plant and twins are `tests/test_cl984_field_miss.py`; the plant failed on
HEAD (2026-11-29: 1 failed, 2 passed; with the build 3 passed). Break test: no holdout, label,
count or cost figure is touched. No settled ruling is re-opened: (c) is not decided. Duplication:
`tools/capability_inventory.py --check "field change"` and `--check "cache miss"` name
`runtime/power_gate.py` and `testing/forward_series.py`, neither a cache reader. The miss reuses
the existing fetch and `_publish`, and the sidecar read reuses `durable_replace.read_shared_text`.

**Simulation leg (planted run):** tests/test_cl984_field_miss.py

**Agreement:** code, vault and research agree that the two fields are different series and that
the cache keys them by symbol alone. They DISAGREE on whether a named field is honoured; the
build makes it so. They do not settle which field a no-field reader should get: that is (c), the
ask.

## 12. Step 1, continued — option (c), which field a non-US daily file means: each candidate broken alone on our stores (2026-11-29, session A11)

This is the ask the assistant routed on 2026-11-20 (*"(c) one field per symbol = a judged-figure
ASK, four steps"*). (b) is built (9270eb7c) and protects a caller that names its field. (c) is
the question of what a caller that names NO field reads, and of which series a non-US strategy
is judged on and stepped on.

**What the stores say causes the alternation.** Measured by reading the live tester registry
(`data/tester/registry.jsonl`, 49 strategies, read only, 2026-11-29): the forward legs are 29
`.US`, 4 FX, 1 crypto and 15 others. Of the 15, ISUS reads its declared `SERIES_SPEC` (SPY.US,
`adjusted_close`). The other 14 pass no field and so read `default_field`'s `close`: S-BG-8878
(ABBN.SW), S-BG-10385 (009150.KO), S-BG-12567 (DPLM.LSE), and HOLD-* on 005930.KO, 1308.HK,
AI.PA, ASML.AS, BHP.AU, DOL.TO, DPLM.LSE, IMO.TO, PME.AU, STN.TO, TIH.TO. Those 14 are exactly
the equities that alternated in section 2. The creation path names `adjusted_close` for the same
symbols. So the file flips because **the creation stage judges a non-US strategy on
`adjusted_close` and the forward stages step it on `close`**: the creation-vs-forward mismatch.

**What a no-field caller does with the series.** `scripts/t1_paper_run.py` steps on it, and *"a
decision on bar d fills at the next bar's close"* (its CL-482 comment). `scripts/t0_parity_run.py`
and `testing/holder_restatement.py` recompute signals on it. `testing/cost_dial.py` prices a
per-share commission from a share price (`per_share_rate_bps(est.side, share_price_usd)`), which is
a price LEVEL. `data_vendors/pit_reconstructor.py` expects raw closes (a contradiction already on
record: ledger, CL-39 dated note, *"`pit_reconstructor` expects raw closes while the daily cache
holds adjusted ones"*).

**Measured restatement by field** (`research/measure_cl984_field_restatement.py` over the live
cache's vintage ledgers, EODHD rows observed from 2026-11-01, consecutive publishes of ONE field):

| Group | Field | Pairs | BACK_ADJUSTED | CORRECTED | Files | Files that restated |
|---|---|---|---|---|---|---|
| non-US equity | `adjusted_close` | 7,070 | 24 (0.34%) | 21 | 91 | 19 |
| non-US equity | `close` | 1,040 | 0 | 5 | 15 | 2 |
| `.US` | `adjusted_close` | 53,209 | 351 (0.66%) | 2,115 | 726 | 442 |
| non-US, field changed between the two | — | 381 | 381 | 0 | — | — |

(FX CORRECTED counts are high under both fields; that is CL-966's weekend bars, not this row.)
91 non-US files already hold `adjusted_close`. Only the 15 the forward legs touch hold `close`.

**No ruling settles it.** The ledger carries R-A1's adjusted preference as engineering, not a
ruling (addendum text under CL-259: *"R-A1 is addendum 286's engineering item ("A1 net-metric"),
not a ruling"*). `default_field`'s docstring says *"Behaviour unchanged"*: it records a default,
not a decision. R2: no disposition to re-ask.

### The candidates, each broken alone

- **(c0) Leave it: (b) only.** Break, measured: the 14 forward legs keep stepping on `close`
  while their judged figure was computed on `adjusted_close`; the file keeps flipping (381
  alternating pairs this month); a no-field reader outside the forward stages (emission, the aux
  feeds, the stem-locating readers of section 5) gets whichever stage wrote last. The three
  R-CL814-2 HOLDs read a raw-close vintage (ledger, A2's note under addendum 1431). Does not close
  the row.
- **(c1) `adjusted_close` for every non-US equity, everywhere** (`default_field` returns
  `adjusted_close` where `split_records.applies_to` is True; FX and crypto unchanged, their two
  fields being identical per section 4). Breaks, measured: (i) the 14 forward legs' series change
  from raw to adjusted, so their forward record from this date steps on a different series than
  before; the 14 holders' past forward rows were stepped on `close`, so each needs a stated seam
  (how the estate records one is not yet read). (ii) An adjusted series restates
  its past on every dividend: 0.34% of non-US pairs, 0.66% of US ones. A fingerprint or a judged
  row's bytes move with it, which the 91 non-US adjusted files and every `.US` file already live
  with (`series/fingerprint.py` classifies it BACK_ADJUSTED, `series/kept_blocks.py` keeps the
  replaced years). (iii) A price LEVEL read from a past adjusted bar is not a price anyone traded:
  `cost_dial`'s per-share commission and `pit_reconstructor` would read adjusted levels. Their
  exposure on the 14 legs is unmeasured here. (iv) The `.US` side has read `adjusted_close` since
  2026-08-28 (ledger, CL-259: commit 6b34c94); whether any price-level fault was logged against it
  is not yet searched.
- **(c2) raw `close` for every non-US equity, everywhere** (the creation path names `close` or no
  field). Breaks, measured: (i) all 91 non-US adjusted files flip to raw, so every judged non-US
  figure was computed on a series the judge would no longer read. They are re-judged, or carry a
  seam. (ii) Raw close drops dividends (up to 11.4% of return a year, 005930.KO, section 4) and
  carries any split `_split_adjusted` cannot confirm (005930.KO's 96% one-day move, DOL.TO's 69%),
  which a returns-based judge reads as returns. (iii) For: raw close restated almost never (0
  BACK_ADJUSTED in 1,040 pairs), so its vintage is stable and it matches `pit_reconstructor`.
- **(c3) `adjusted_close` for returns everywhere, raw `close` read only where a price LEVEL is
  consumed** (the assistant's step-3 candidate of 2026-11-20). Breaks, measured: (i) this is
  option (a)'s two-file shape with the plain name holding `adjusted_close`. Section 5's break
  carries: every stem-locating reader then reads adjusted, which is what the returns readers
  want. The level readers must name `close` and so get their own file. (ii) Fetch cost: EODHD's
  end-of-day response carries both fields in one row (`eodhd_adapter`'s bar has `close` and
  `adjusted_close`; `tests/test_cl984_field_miss.py`'s fake reproduces that shape), so one request
  could write both. Unmeasured whether the adapter is called once or twice today. (iii) Which
  readers consume a level is not yet a closed list: `cost_dial`, `pit_reconstructor` and the live
  order price (CL-979's path, `scripts/t2_live_run.py`) are found. A reader missed here would read
  an adjusted level. (iv) The 14 forward legs' series change, as in (c1)(i).

**Left open for steps 2-3:** which readers consume a price LEVEL (closes (c3)(iii)); whether the
forward legs' switch needs a seam row or a re-start; and what the vendor and the literature say
an adjusted series is safe for.

## 13. Step 2 — the sources, graded, read at each of step 1's breaks (2026-11-29, session A11)

### The price-level readers, traced in the code (closes step 1's (c3)(iii) as far as the code goes)

A grep of `share_price`, `price_level` and `notional` across the library and scripts (gates and
tests excluded) finds every per-share or level-priced cost. Where each one's price comes from:

- `scripts/loop_background.py` (the creation loop's station charge and registry cost):
  `share_price_usd=(series[-1][1] if series else None)` and `_px = series[-1][1]`, which is the NEWEST
  bar of the daily series.
- `scripts/t2_live_run.py` `_price_of`: *"the last cached daily close on or before the cycle
  day (data/cache/<sym>_daily.csv, the same cache the loops read)"*, which is the newest bar on a
  live cycle and a PAST bar on a replayed one.
- `testing/cost_dial.py`, `research/cell_cost.py`, `prospecting/cost_coverage.py`,
  `research/premium_stage.py`: take the price a caller hands them (`price_of`, `prices.get(inst)`);
  their callers are the two above, or a fixed rank price (`basket_lane.RANK_SHARE_PRICE_USD`).
- `data_vendors/pit_reconstructor.py` takes vendor BARS carrying both fields and recomputes
  `adjusted_close` from `bar.close` (its line 62: `adjusted_close=bar.close * factor`). Its input
  is a bar with both fields; whether any caller hands it bars built from the one-field daily file
  is not traced here (its callers: `series/seam_repair.py`, `runtime/candidate_values.py`,
  `data_vendors/base.py`).

**Measured, the newest bar:** on all 441 cached `_ohlcv` files that carry both fields (334 `.US`,
50 non-US, 53 crypto, 4 FX; live cache, read only, 2026-11-29), the newest bar's `adjusted_close`
equals its `close` to 1e-4 on every file. Back-adjustment moves only the PAST. So every reader of
the newest bar (the loop's charge, a live cycle's price) reads a traded price under any field. The
level exposure of (c1) is confined to a REPLAYED past day's price in `t2_live_run._price_of` (CL-979's
path).

### Graded sources

| Grade | # | Source (for a B, what its publisher sells) | Depth | What it says | Bears on |
|---|---|---|---|---|---|
| A | 1 | Hartzmark, S. M. and Solomon, D. H., "Reconsidering Returns", Review of Financial Studies 35(1), 343-393, 2022 (doi 10.1093/rfs/hhab015). Read in full in its NBER working paper text, w27380 (67 pages, extracted locally) | full text | *"Major indices ignore dividends thereby underreporting market performance."* and *"Examining returns, $1 from 1926 was worth roughly $5,000 in 2015, while with price changes alone the $1 grew to roughly $150."* | (c2)(ii) and (c0): a price-only series understates a holding's performance by orders of magnitude over long spans, so a raw close is not a performance series. US (CRSP) data; its non-US remark is about Germany's pre-1987 price index, not about trading rules |
| B | 2 | Portfolio Optimizer, "Adjusted Prices Without Look-Ahead Bias", portfoliooptimizer.io/blog/adjusted-prices-without-look-ahead-bias/, updated 2022-07-03 (sells an API computing forward-adjusted prices, the remedy it argues for) | full page; quote as the fetch tool's extractor returned it | **Contrary.** *"the standard way of computing adjusted historical prices is a source of look-ahead bias"*; *"the adjusted close prices retrieved on 04th May 2022 and on 18th June 2022 differ over the whole period"* | (c1)(ii): a back-adjusted series is a moving vintage, as step 1 measured (0.34% of non-US pairs back-adjusted). One US ETF; no size of the bias on a rule |
| B | 3 | Harris, M., "Effect Of Dividend Adjustments on Portfolio Backtests", Price Action Lab, 2018-07-23, priceactionlab.com/Blog/?p=36957 (sells signals, strategy subscriptions, reports and DLPAL software) | full page; quotes as the extractor returned them | *"In this case CAGR for adjusted data is larger by about 75 basis points."*; *"The conclusion is that the choice of unadjusted vs. adjusted data has limited impact on backtest results."* He prefers raw prices to stay consistent with actual trades | (c1) vs (c2) on rules: on two US Dow-30 rules (current members only, so survivorship-biased) the field moved CAGR by 60-75 bps and the trade count by under 3%. Argues both ways: small for rotation rules, larger than nothing |
| C | 4 | Verkhivker, A., Chicago Booth Review, 2018-01-23 (university magazine, second-hand report of source 1) | full page | the Dow and S&P 500 *"compute their market index using only price changes of stocks without adjusting for dividend payments"* | nothing beyond source 1; not leaned on |

**NOT USED** (abstract only or unreadable in this run): Day and Wang 2002, Journal of Empirical
Finance 9(4) (paywalled); the CRSP Data Description Guide's RET/RETX definitions (PDF not
extracted); Sullivan, Timmermann and White 1999; Zakamulin 2018 (abstract only, and about signal
timing, not dividends). The vendor's own definitions (EODHD, section 10) stand as read there.

### What the sources do to step 1's breaks

- **(c0) leave it:** source 1 (A) says the two fields measure different things at a scale that
  moves any long-horizon figure. Section 4 measured the same on our symbols (up to 11.4% a year).
  A judged figure and a forward record on different fields are not the same experiment. (c0)'s
  break stands and is graver.
- **(c2) raw everywhere:** source 1 (A) breaks it as a performance series. Source 3 (B) says the
  effect on two rules' backtests is small (60-75 bps CAGR). Our 005930.KO and DOL.TO unconfirmed
  splits (96%, 69% one-day moves) are not small; Harris's US large caps carry no such split in
  his raw data. (c2) stays broken on our stores.
- **(c1) adjusted everywhere:** source 2 (B, contrary) is the case against: a back-adjusted series
  restates its past, and a figure computed on it is tied to a download date. Our stores already
  keep the vintage (fingerprint, `kept_blocks`, the vintage ledger), and step 1 measured how
  often it moves. The level break shrinks to one reader: a replayed past day in
  `t2_live_run._price_of`. Every newest-bar reader is unaffected (441 of 441 files).
- **(c3) adjusted for returns + raw for levels:** with the level readers traced, the only one that
  would need the raw file is `t2_live_run._price_of` on a replayed past day. That is CL-979's
  live path, which is an ask of its own. (c3) reduces to (c1) plus that one reader.

**E, worth pre-registering (from the research leg and source 3):** how often the forward legs'
own rules (ma_cross, breakout, buy-and-hold) give a different signal or P&L on `adjusted_close`
than on `close`, on our 14 non-US forward symbols. That is step 4's simulation.

## 14. Step 3 — the recommendation, from steps 1 and 2, before any pre-registration (2026-11-29, session A11)

**Recommendation: (c1). A non-US equity's daily file means `adjusted_close`, for every reader.**
`default_field` returns `adjusted_close` wherever the symbol carries corporate actions
(`split_records.applies_to` True). FX and crypto are unchanged: their two fields are one series
(section 4).

**Why, from the steps:**
1. It ends the alternation at its cause. The 14 forward legs and the creation path would name the
   same field (step 1), so the judged figure and the forward record stand on one series.
2. It is the field 91 of the 106 non-US files already hold, and every `.US` file since 2026-08-28.
   It re-judges nothing (step 1). (c2) would put all 91 on a new series.
3. A price-only series is not a performance series: source 1 (A), and section 4's measure on our
   symbols (up to 11.4% a year, and 96% and 69% one-day split artefacts). That breaks (c2) and
   (c0).
4. The contrary case (source 2, B) is that back-adjustment restates the past. The stores keep
   every vintage (fingerprint, `kept_blocks`, vintage ledger), and step 1 measured the restatement
   rate at 0.34% of non-US pairs. How much a restatement moves a rule's signal is not yet
   measured. Step 4 measures it, and (c1) is not recommended without it (criterion K4 below).
5. Every price-level reader reads the newest bar, where the two fields are equal (441 of 441
   files, step 2). The one exception is a replayed past day in `t2_live_run._price_of`, which is
   CL-979's live path and stays with CL-979's own ask. (c3) reduces to (c1) plus that one reader,
   so it is not a separate build here.

**Refinements to (c1), none of them a new option:**
- **(r1) The forward legs' seam.** The 14 legs switch from `close` to `adjusted_close` on a dated
  day. Their past forward rows stay as stepped and are not rewritten (S6 spirit: a record of
  what was read). Each leg's record names the field it stepped on from that day.
- **(r2) The three R-CL814-2 HOLDs** (S-BG-8878 ABBN.SW, S-BG-10385 009150.KO, S-BG-12567 DPLM.LSE)
  read a raw-close vintage. Recommended: re-check each once on `adjusted_close`, the field it was
  judged on, rather than keep a HOLD that stood on the other field. Whether they keep HOLD until
  then is Hussain's (A2 put that to him under addendum 1431). This recommendation does not
  pre-empt it.

**What goes to Hussain (R-CL984-1, once step 4 reads):** (c1) as the field for non-US equities;
(r1) the dated seam for the 14 forward legs; (r2) the re-check of the three HOLDs on the judged
field. Engineering after a yes: `default_field` and its docstring; a test that a no-field
non-US equity read gets `adjusted_close`; a field-mismatch check between judged row and forward
leg. (b) stays as built.

### The criteria step 4 will apply, fixed now (pooling fixed: PER CELL, every cell must pass)

A cell is one (world kind × rule × seed). Rules: ma_cross, breakout, buy-and-hold (the forward
legs' families). Worlds are planted: a daily price path with dividends at a drawn yield, and in
some worlds a split the split records do not confirm. For every series compared, truth is the
planted total return.

- **K1 (c1 is a performance series):** on dividend worlds, the rule's annualised return computed
  on the adjusted series is within 0.002 a year of the same positions' total-return truth, mean
  over the cell's worlds.
- **K2 (c1 carries no split artefact):** on unconfirmed-split worlds, no one-day return on the
  adjusted series exceeds the planted day's true move by more than 0.01.
- **K3 (judged = forward under c1):** the strategy return the judge computes and the one the
  forward stage steps on, over the same window, differ by 0 under c1. Under c0 (judge adjusted,
  forward close) they differ by at least half the planted yield, mean over the cell's worlds.
- **K4 (the contrary, restatement):** for ma_cross and breakout, recompute the signal on the
  adjusted series as downloaded before and after a later dividend's back-adjustment. The share of
  past days whose position flips is at most 1% per restatement, mean over the cell's worlds.

**Provenance of the four thresholds (R1), all CHOSEN A PRIORI:** K1's 0.002 a year is a tenth of
the smallest annual field gap section 4 measured on an equity with dividends (about 0.5% to 1.0%,
derived from data), so a miss of the dividend would exceed it at least fivefold. K2's 0.01 is
below the smallest split artefact measured (DOL.TO 69%) by a wide margin and above float noise.
K3's "half the planted yield" puts the c0 plant's expected gap (about the full yield) well clear of
the line. K4's 1% per restatement is chosen as the point where one restatement in a hundred
pairs (step 1 measured 0.34%) would flip under 0.01% of a record's days. That is small beside the
60-75 bps CAGR effect source 3 reports for the field choice itself.

**Plants (must FAIL their criterion):** (c2) on K1 (misses by about the yield); (c2) on K2 (carries
the split); (c0) on K3. **Twin (must PASS everything):** a world with no dividend and no split,
where the two fields are identical. **Decision rule:** (c1) is recommended as stated if K1-K4
pass in every cell on every seed and the plants fail as stated. If K4 fails, the recommendation
changes to report the restatement cost to Hussain alongside (c1) and (c2), with no
recommendation of (c1) alone. If K1-K3 fail, (c1) is withdrawn.

A measurement leg on our 14 symbols (both fields over one window: how often each rule's position
differs) is reported beside the simulation, with no pass or fail word.

## 15. Step 4 — pre-registration, committed before the gate exists (2026-11-29, session A11)

**Gate to come, committed ALONE after this section and before any scored run:**
`scripts/mc_cl984_field_choice.py`. Pure simulation, stdout only, writes nothing.

**Worlds** (every figure CHOSEN A PRIORI, R1):
- 2,520 daily bars (ten years of 252). Log returns are iid normal with drift 0.06/252 and
  volatility 0.25/sqrt(252), a generic equity. Start price 100.
- Dividends are quarterly (every 63 bars). The annual yield y is drawn uniform on [0.01, 0.06],
  the range of the dividend gaps section 4 measured. On an ex-date the raw close drops by
  D = (y/4) × the previous close.
- **Kinds:** DIV (dividends, no split); SPLIT (dividends plus one split, ratio drawn from {2, 5, 10,
  50}, the last being 005930.KO's, at a bar drawn uniformly in the middle 80%, NOT confirmed, so the
  raw series carries it as `_split_adjusted` would leave it); TWIN (no dividend, no split).
- **Truth** is the total-return series (dividend reinvested at the ex-date close). **Adjusted** is
  the back-adjusted close as of the download bar: each bar is multiplied by the product, over every
  later event, of (1 − D / previous close) for a dividend and 1/ratio for a split, the method the
  vendor describes (*"adjusted for both splits and dividends"*, section 10). **Raw** is the traded
  close.

**Rules** (the forward legs' families): ma_cross (long when the 20-bar mean of the series is
above the 100-bar mean, else flat); breakout (enter long on a close above the prior 55-bar high,
exit on a close below the prior 20-bar low); buy-and-hold (long from bar 100). The decision on
bar t takes the return of bar t+1, as the forward stage fills (*"a decision on bar d fills at the
next bar's close"*). Annualised return = 252 × the mean daily strategy return.

**Cells:** kind (DIV, SPLIT, TWIN) × rule (3) × seed. **Seeds:** 984, 20261129, and fresh 7 (declared
now). **200 worlds per cell.**

**Criteria, exactly as section 14 fixed them, per cell:**
- **K1** (DIV and SPLIT cells): |mean over worlds of (annualised return of the rule's positions,
  evaluated on Adjusted) − (the same positions evaluated on Truth)| ≤ 0.002. The positions are
  computed on Adjusted.
- **K2** (SPLIT cells): over every world and every bar, max |one-day return of Adjusted − one-day
  return of Truth| ≤ 0.01.
- **K3** (DIV and SPLIT cells): the judge's annualised return (rule computed and evaluated on
  Adjusted) minus the forward stage's (computed and evaluated on the forward field) is exactly 0
  under c1, which reads Adjusted. The c0 plant's forward stage reads Raw; its mean absolute
  difference must be ≥ 0.5 × the mean planted y of the cell.
- **K4** (ma_cross and breakout, DIV and SPLIT cells): the positions computed on Adjusted as
  downloaded at bar 2,520 − 63 (before the last dividend), against the positions on Adjusted as
  downloaded at bar 2,520, over the days both cover. The share of days whose position differs,
  mean over worlds, is ≤ 0.01.
- **Plants:** c2 (positions and evaluation on Raw) must FAIL K1 and K2. c0 must FAIL K3 by the
  rule above. **Twin:** every criterion passes, and Raw equals Adjusted bar for bar.
- **Decision rule (section 14):** (c1) is recommended as stated if K1-K4 pass in every cell on
  every seed and the plants fail as stated. If K4 fails, the restatement cost goes to Hussain
  beside (c1) and (c2), with no recommendation of (c1) alone. If any of K1-K3 fails, (c1) is
  withdrawn. A plant that does not fail as stated is reported as a defect of the gate, not
  explained away.

**Predictions stated before any run** (so a pass is not read as more than it is):
1. **K1 and K4 may pass by construction.** A multiplicative back-adjustment makes Adjusted's daily
   return equal Truth's, and a later event scales the whole past by one constant, to which a
   ratio-of-means or a high/low rule is invariant. If so, the gate shows (c1) is exact in this
   model. It does not show robustness to a vendor using an ADDITIVE adjustment, which the gate
   does not model. That is a stated limit.
2. **The c0 plant may not reach 0.5 × y on ma_cross and breakout** in DIV cells. Their exposure is
   partial (perhaps 40-60%), and the dividend gap scales with exposure. If it falls short, the
   plant has not failed as stated, and that is reported. The threshold is not moved (R3: nothing
   about the check changes to accommodate the result).

**Measurement leg** (reported, no pass or fail word): on the 14 non-US forward symbols, both
fields fetched once each through the existing EODHD adapter over 2016-01-01 to 2026-11-28. For
each rule, the share of days whose position differs between the fields, and the annualised
return gap. Script to come with the results: `research/measure_cl984_field_rules.py`.

## 16. Step 4 — results (2026-11-29, session A11)

The gate `scripts/mc_cl984_field_choice.py` (committed alone at 294b6f7d) was run as committed
against its pre-registration (d0ce86c6), on the fixed seeds 984 and 20261129 and fresh seed 7, at
200 worlds per cell: `py -3.14 scripts/mc_cl984_field_choice.py --seed 7 --worlds 200`.

**c1's criteria: all pass, in every cell on every seed.**
- K1: |mean gap of the rule on Adjusted vs Truth| is 0.00000-0.00003 a year, against 0.002.
- K2 (SPLIT): the largest one-day Adjusted-vs-Truth gap is 0.00078-0.00097, against 0.01.
- K3: judge minus forward is 0.000 under c1.
- K4: no position flips after a later dividend's back-adjustment (0.00000), against 0.01.
- TWIN: Raw equals Adjusted bar for bar, and everything holds.

**Plants.**
- c2 fails K1 everywhere. It misses truth by 0.0116-0.0188 a year on DIV and 0.034-0.114 on
  SPLIT.
- c2 fails K2 everywhere. The split day reads as a 1.00-1.03 one-day error.
- c0 fails K3 in 15 of 18 DIV/SPLIT cells.
- **c0 does NOT fail K3 as stated in the three DIV breakout cells**: 0.01600, 0.01565 and 0.01505
  against lines of 0.01723, 0.01862 and 0.01793, on seeds 984, 20261129 and 7.

| Seed | DIV ma_cross c0 / line | DIV breakout c0 / line | DIV buy_hold c0 / line |
|---|---|---|---|
| 984 | 0.02109 / 0.01723 | **0.01600 / 0.01723** | 0.03278 / 0.01723 |
| 20261129 | 0.02456 / 0.01862 | **0.01565 / 0.01862** | 0.03543 / 0.01862 |
| 7 | 0.02200 / 0.01793 | **0.01505 / 0.01793** | 0.03410 / 0.01793 |

**Reading, against the pre-registered rule.** The rule recommends (c1) "as stated" when K1-K4 pass
in every cell on every seed AND the plants fail as stated. The criteria all pass; one plant falls
short in three cells. Per the pre-registration, that shortfall is *"reported as a defect of the
gate, not explained away"*: the c0 plant's line (0.5 × y) was set for full exposure. Breakout is
in the market part of the time, so judge and forward differ by about 0.43 × y on it, which is
prediction 2 realised. The line is not moved (R3). So the rule's condition for "(c1) as stated"
is **not met in full**, and none of its branches covers a plant shortfall. (c1) goes to Hussain with
the shortfall named. The gap it measures (1.5% a year between judge and forward on breakout) is
still a material mismatch, and it is the mismatch (c1) removes.

**Prediction 1 realised as well.** K1 and K4 pass nearly by construction in a multiplicative
back-adjustment model. The gate shows (c1) is exact in that model, not robust to an additive
adjustment, which it does not model (stated limit).

**Measurement leg** (pre-registered, no pass or fail word):
`py -3.14 research/measure_cl984_field_rules.py --since 2016-01-01 --until 2026-11-28`. The 14
forward legs cover 13 symbols, since DPLM.LSE carries both S-BG-12567 and HOLD-DPLM.LSE. Section
15's "14 non-US forward symbols" should read 14 legs on 13 symbols.

| Symbol | ma_cross: days differing / ann gap | breakout: days differing / ann gap | buy_hold: ann gap |
|---|---|---|---|
| 005930.KO | 0.029 / +0.1085 | 0.022 / +0.0899 | +0.1138 |
| 009150.KO | 0.005 / +0.0214 | 0.000 / +0.0053 | +0.0099 |
| 1308.HK | 0.038 / +0.0409 | 0.037 / +0.0557 | +0.0866 |
| ABBN.SW | 0.035 / +0.0301 | 0.019 / +0.0283 | +0.0334 |
| AI.PA | 0.078 / +0.0563 | 0.078 / +0.0435 | +0.0593 |
| ASML.AS | 0.004 / -0.0022 | 0.016 / +0.0063 | +0.0086 |
| BHP.AU | 0.064 / +0.0412 | 0.049 / +0.0538 | +0.0614 |
| DOL.TO | 0.012 / +0.0051 | 0.005 / -0.0051 | +0.0666 |
| DPLM.LSE | 0.007 / +0.0146 | 0.021 / -0.0028 | +0.0152 |
| IMO.TO | 0.019 / +0.0294 | 0.009 / +0.0044 | +0.0232 |
| PME.AU | 0.002 / +0.0016 | 0.000 / +0.0015 | +0.0043 |
| STN.TO | 0.014 / +0.0043 | 0.009 / +0.0081 | +0.0124 |
| TIH.TO | 0.018 / +0.0158 | 0.026 / +0.0241 | +0.0148 |

"Ann gap" is the rule run and evaluated on `adjusted_close` minus the same on `close`, so it is
what c0 makes the forward record lose against the judged figure. On the real symbols the two
fields change 0-7.8% of a rule's positions. They move a rule's annual return by up to 11 points
(005930.KO) and by 1-6 points on most. For S-BG-8878 (ABBN.SW, ma_cross): 3.5% of days and 3.0
points a year. For S-BG-10385 (009150.KO, breakout): 0% and 0.5 points. For S-BG-12567 (DPLM.LSE,
ma_crossover): 0.7% and 1.5 points.

**The ask, R-CL984-1 (to amos-assistant).** (c1) as section 14 states it, with (r1) and (r2), and
with the plant shortfall and both stated limits put in front of Hussain.

## 17. Provisional build of (c1), (r1) (2026-12-02, session A9, worktree wt-A9)

Dispatched in batch B-2026-12-02b (Hussain, 2026-12-02: "all 14 with the four research ones built
provisionally"). Built PROVISIONAL on section 14's recommendation; R-CL984-1 is still his.

- **Built.** `market_data.NON_US_ADJUSTED_DEFAULT` (held False), `_declared_adjusted`, `default_field`
  (a non-US equity, `split_records.applies_to` True, resolves `adjusted_close` once declared; FX,
  crypto, indices, commodities, bonds and money unchanged) and `field_of(spec)`, the one resolution
  `get_daily` now uses. Under the declaration a no-field reader of a non-US equity is protected like
  a named one: a file the other field left behind is a cache MISS.
- **(r1).** `scripts/t1_paper_run.py` puts `field` and `field_from` (named / default) on each daily
  leg's record (`tail_exclusion`), so the day the 14 legs move to `adjusted_close` is a dated seam on
  the record, and past rows are never rewritten.
- **What the mechanism does that the check does not require (R3).** The plant asks only that
  `default_field` resolve `adjusted_close`. The build also closes the stale side: a no-field reader
  can no longer keep serving a `close` file once the default is a declaration. The leg record also
  names the field it stepped on. A split-adjustment is never applied over the vendor's adjusted daily
  close, because `split_adjustment` and `adjusted_daily_witness` read the same declaration.
- **Held.** Flipping the constant moves what the live forward legs step on, so that is Hussain's act.
  On his yes: set True, retire `test_the_live_act_is_held_until_the_ruling`, and re-check (r2)'s three
  HOLDs on `adjusted_close`. (r2) is not built. It is a re-check and waits on the same word.
- **Tests.** `tests/test_cl984_c1_adjusted_default.py`. On HEAD: 8 collected, 4 failed (the plants), 4
  passed (the twins). The r1 pair failed with the runner change reverted. Build: 10 collected, 10 passed.
- **Break-test (addendum 411's seven).** Reused holdout: none, as no figure is fitted. Hindsight labels:
  none. Small N: section 16's per-cell K1-K4 hold. Uncounted trials: one option. Cost: none moves.
  Settled ruling re-opened: none, and (b) stays as built. Duplicate module: none, as it extends the one
  declaration `default_field` already was.
- **Not built, named.** The field-mismatch check between a judged row and its forward leg, from
  section 14's engineering list. With (c1) on, both resolve `adjusted_close` by construction. The check
  would guard a future divergence, and it is left open for the hand-off.

**Agreement:** the code (one resolution, `field_of`), the vault row (alternation by last writer) and
the research (A: price-only understates performance; B contrary: restatement, measured 0.34%) agree
on (c1). They disagree only on restatement risk, which the vintage store keeps visible.

## 18. RULED and turned on (2026-12-03, session A9, worktree wt-A9)

Hussain ratified R-CL984-1 as recommended in ledger addendum 1542 item 19: *"(c1) as built;
NON_US_ADJUSTED_DEFAULT turns on and its held test retires; (r2), re-checking the three R-CL814-2 HOLDs
on adjusted_close, rides the same word."*

- **On.** `market_data.NON_US_ADJUSTED_DEFAULT = True`, with its ruling cited on the constant. The held test
  `test_the_live_act_is_held_until_the_ruling` is retired by function identity and replaced by
  `test_the_ruled_declaration_is_on`, which is RED at HEAD. The two off-path twins now set the flag False
  explicitly and are kept as the revert. It reaches the standing loops only through an adopted release.
- **(r2), built and OWED on adoption.** The route already exists:
  - `run_convention_recheck --list` on the live root (read-only, 2026-12-03) shows all three HOLDs owed
    (`SERIES_MOVED`). Their 2026-11-20 re-checks stood on field `close`.
  - But `--run` re-checks every owed pass, and 12 were owed, each a COUNTED trial in the live KC4 pool.
  - `--only SID` (repeatable, `select_only`) is built so the ruling's three are counted and no others. A
    named pass that is not owed reads NOT_OWED and is never run, recorded or counted.
  - Under amos-assistant's routing of 2026-12-03 (option (a)), the three run only after the release carrying
    (c1) is ADOPTED, so the counted re-check reads `adjusted_close` through released code. No live write is
    made from worktree code.
  - The command, to be run on adoption from the release:
    `run_convention_recheck.py --run --as-of <day> --only S-BG-8878 --only S-BG-10385 --only S-BG-12567`.
- **Tests.** `tests/test_cl984_c1_adjusted_default.py` and `tests/test_cl979_price_from.py`: 24 collected and 24
  passed before the flips, 25 collected and 25 passed after. `tests/test_cl984_r2_only_filter.py` (new): on
  HEAD 3 collected, 2 failed (the plants), 1 passed (the twin); after the build 3 passed. With the
  convention-recheck neighbours, 54 passed.
- **What the flip moved, found by the focused set, and how each was met.** 1176 collected, 1173 passed,
  3 failed. All three pinned the pre-ruling default on the split-record path:
  - `tests/test_f70_data_acts.py::test_the_daily_field_has_one_declaration` asserted `ISUS.LSE` resolves
    `close`. It now asserts `adjusted_close` and keeps `close` under the declaration off.
  - `...::test_the_data_layer_reads_records_from_the_cache_and_never_raises` exercised split records on a
    non-US RAW-close series. That path is now reached only with the declaration off, so the test pins it
    off with its assertions unchanged. A new twin,
    `test_a_non_us_daily_series_is_the_adjusted_close_and_is_never_touched`, proves the vendor's adjusted
    close is never re-adjusted (seed 739539's false jump). That test file went from 19 collected to 20,
    and all 20 pass.
  - `tests/test_cl243_split_window.py::test_the_window_gate_is_green_and_its_twin_plant_red`: the gate
    `scripts/mc_f70_data_acts.py` stayed GREEN, but its `no_hold` plant stopped firing. Its daily
    raw-close scenarios became unreachable. The gate is PINNED to the raw-close path it was written for,
    `market_data.NON_US_ADJUSTED_DEFAULT = False` inside its `main`, with a dated comment. No invariant,
    line, seed or plant changes (R3: the check is not changed to accommodate the build; its subject is
    stated). It is committed ALONE.
  - The limit, stated: a caller that NAMES `close` for a non-US equity now gets no split adjustment,
    because `split_adjustment` reads the declaration, not the named field. No production caller names
    `close`, since the creation universe names `adjusted_close`. This is recorded rather than built.
