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
