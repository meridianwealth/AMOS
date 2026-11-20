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
