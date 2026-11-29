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
