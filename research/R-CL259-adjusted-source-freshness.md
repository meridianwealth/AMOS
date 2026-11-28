# R-CL259 — the breadth reader stands on the newest ADJUSTED file, never a raw one, and says which

*Cluster F13-BREADTH-AND-THEME, fault CL-259 (logged by the F77 fold, addendum 712). Session
prod-8a, 2026-10-15..16. Module `adaptive_apex/series/adjusted_source.py`; readers
`scripts/mc_family_collinearity.py` `_cached_series` / `_cached_source` and `tools/breadth.py`
`_reference_streams`; gate `scripts/mc_cl259_adjusted_source.py`; tests
`tests/test_cl259_adjusted_source.py`.*

## Gap

CL-259 (verbatim): *"The breadth record's reference-series reader prefers each series' one-off
adjusted file, and for AMD and BTC that file stopped on 2026-09-01 / 09-02 and nothing refreshes
it, so the yearly record measures them on a frozen window while their daily files are current."*

**What the estate did in the gap's absence.** `_cached_series` read `<stem>_ohlcv.csv` whenever
it existed, else `<stem>_daily.csv` — the order `held_book.load_adjusted_series` and
`measure_strategy_metrics._series` apply, and `cache_provenance.PREFERRED_SUFFIXES` pins. The
`_ohlcv` files are a one-off fetch (`market_data.get_daily_ohlcv`; `refresh=True` is passed by
`scripts/measure_proxy_fidelity.py` alone, for its own symbols): 116 of 131 paired files end
2026-09-01. The `_daily` files are refetched by the creation loop: 117 of 131 end 2026-10-14.
Since F77 a SCHEDULED take refuses on a stale series, so on 2027-10-13 the record would have
refused rather than lied — and refused every year until someone refetched by hand.

**What the build does that the check does not require (R3).** The check is "AMD and BTC read
current". The resolver answers, for ANY stem, which file is the newest ADJUSTED source and why:
adjustedness is read from each file's own record (the `_ohlcv` column; the `_daily` sidecar's
`field`; the asset class's absence of corporate actions), never from the file's name; a raw file
is never chosen while an adjusted one exists; a raw-only stem is returned RAW and SAYS SO; and
every read names the file chosen, the files superseded, each file's last bar and the vintage it
was fetched on — so the breadth record (`series_source`) is reproducible from the file it NAMES.

## Differential — what else could explain the frozen window

| Candidate | Read | Verdict |
|---|---|---|
| the daily file is RAW, so the frozen adjusted file is the only honest source (R-A1's stated basis) | `market_data.get_daily` at d580002 (2026-09-03) and today: `field = spec.field or ("adjusted_close" if .US else "close")`; 80 `.US` daily sidecars, all `field: adjusted_close`; 0 raw | **refuted** — the premise was false on the day R-A1 was written (commit 6b34c94, 2026-08-28, predates it) |
| the `_ohlcv` file carries a different, better adjustment | log returns on the 3,300-bar overlap: 111 of 131 pairs agree on every bar to 1e-3; the 20 that differ do so on a handful of bars (INFY 55, NTDOY 24, the rest 1–6) | refuted as "better": the differences are the vendor's retroactive re-adjustment between two fetch dates, i.e. two VINTAGES, not two methods |
| something refreshes the `_ohlcv` files and merely failed | grep for `get_daily_ohlcv(` callers; `refresh=True` only in `measure_proxy_fidelity.py`; the files' mtimes 2026-09-02 15:07–15:09 | refuted: nothing is wired to refresh them |
| the stale check (F77) is the fix | `tools/breadth.py` `STALE_DAYS`: it DETECTS and REFUSES; it reads no other file | refuted as a fix: a refusal every year is the gap, named |

## Pre-mortem — how this could be wrong a year from now

1. A `.US` universe entry with `field: close` appears and the daily file IS raw. **Guarded**: the
   sidecar's field is read; a raw equity file is ineligible and named (test, plant `newest_any`).
2. The sidecar is missing or unreadable (CL-183's shape, 134 malformed `_ohlcv` sidecars).
   **Guarded**: an unreadable daily sidecar on an equity reads adjustedness UNKNOWN, not
   adjusted (test); for the `_ohlcv` file the column itself is the record.
3. The vendor re-adjusts history, so this year's current file is a different vintage from last
   year's record. **Measured and bounded**: on the SAME window the two files' effective rank
   differs by 0.0000 (AMD) and 0.0001 (BTC); the record carries `fetched_on` per file.
4. A frozen `_ohlcv` file is still the newer one for some stem and the rule picks it. **Correct by
   design**, and it happens today: ISUS_LSE's `_ohlcv` ends 2026-10-15 while its daily ends
   2026-09-18 with `field: close` on an equity — the ohlcv wins and the daily is named ineligible.
5. The money-path readers keep the old order and a session assumes this fold fixed them.
   **Logged**: CL-279 (F47), with the measurement.

## Route (R4, in order)

1. **Our own data.** `data/cache/AMD_US_ohlcv.csv` ends 2026-09-01 (9,234 bars, mtime 2026-09-02
   15:08); `AMD_US_daily.csv` ends 2026-10-14 (then 10-15), sidecar `field: adjusted_close`,
   first value 4.1239 == the ohlcv's `adjusted_close` on 1990-01-02.
2. **The failing thing's own docstring.** `_cached_series`: *"the same preference
   `research/held_book.load_adjusted_series` applies under R-A1, read here rather than
   re-decided."* The owner is R-A1's basis, one step down.
3. **The provenance AND ITS SCOPE.** `measure_strategy_metrics._series`: *"R-A1 (2026-09-16):
   PREFER adjusted_close (split-corrected) from the ohlcv file — the daily `value` column is RAW."*
   Scope: a `.US` entry with `field: close`. The cache holds none. **Clause (a): the two owners
   (`market_data.default_field` and R-A1's comment) contradict, and that is the finding.** R-A1 is
   an engineering build item (addendum 286, "A1 net-metric"), not a ruling.
4. **Who consumes the value.** `tools/breadth.py` (`_reference_streams` → the record and `admit`),
   `scripts/mc_f13_breadth.py`, `scripts/mc_family_collinearity.real_measurement`; and on the money
   path `held_book.load_adjusted_series` (g4, `forward_edge_check`, `mc_live_edge_monitor`) and
   `measure_strategy_metrics._series` (T2's `strategy_metrics.json`).
5. **The store.** `artifacts/breadth/breadth_2026-10-13.json`: no `data_through` (pre-F77), the
   AMD/BTC rows measured on windows ending 2026-09-01 / 09-02. `data/tester/strategy_metrics.json`
   rows S-BG-0238/0239: *"adjusted-close replay, 9234 bars"* — the frozen file's count.
6. **The ledger.** Addendum 712 logs CL-259 from L65's LEFTOVERS; addendum 286 is R-A1's origin.
7. **External research** — below.

## Research, graded

| Grade | Source | Quote | What it settles here |
|---|---|---|---|
| A | Croushore & Stark, "A real-time data set for macroeconomists", *J. Econometrics* 105 (2001) 111–130 — read from the Philadelphia Fed working paper (wp01-10) and the published abstract | a data set of "vintages" is needed because results "depend on the data vintage" they were computed on; the set carries "a new vintage of the data set every three months" | DECIDES that a record must name the vintage it stood on: `series_source` carries each file's `fetched_on` and last bar, so a re-read reproduces the record from the named file rather than from whichever file wins that day |
| A | Ince & Porter, "Individual Equity Return Data from Thomson Datastream: Handle with Care!", *J. Financial Research* 29(4) 2006 — **CITED AND NOT QUOTED** (abstract only); replicated by Rossi 2011 below, who quotes its findings | (abstract) raw Datastream data "can distort conclusions", screening restores inferences comparable to CRSP | corroborates: a series file is a vendor artefact to be screened, not a source to be trusted by name |
| A | Rossi, F., "U.K. cross-sectional equity data: do not trust the dataset!", MPRA 38303 (2011), read from the PDF — **argues the other way** on remedy | "We confirm all the troubling findings of Ince and Porter (2006)"; getting an error-free sample "is likely to be impossible unless one can avail of a second data source to cross-check"; "Datastream should be avoided if possible" | ARGUES AGAINST relying on any one file: his remedy is a second SOURCE. This build has only one vendor, so it cross-checks the vendor's two FILES against each other (111/131 agree to 1e-3 on every return) and records disagreement as vintage, not as truth |
| B | EODHD knowledge base, "Adjusted close and close: what's the difference" (the vendor, selling the data) | "close ... is a raw value"; adjusted for "splits and dividends"; "prices get adjusted back in time from the date when an affecting event occurred"; "When we do adjustments, we keep 4 decimal places" | SHAPES two things: a `.US` `adjusted_close` file is a MOVING vintage (so two fetch dates legitimately differ — the 20 disagreeing pairs), and the two files' agreement must be judged at return level, not value level |
| B | this estate's own `data_vendors/pit_reconstructor.py` docstring (engineering, no sale) — **argues the other way** on method | "`adjusted_close` as returned by any vendor is computed retroactively using every split/dividend known *today*" | the point-in-time objection to vendor adjustment. Not adopted here: the breadth statistic is a correlation structure over 3,300 bars and the same-window swap moves it by ≤ 0.0001; the objection is recorded as a limit, and the vintage is recorded so a future reader can act on it |

CITED AND NOT QUOTED (shapes nothing): the EODHD forum thread "Adjusted Close versus Close"
(unreachable: `forum.eodhd.com` did not resolve on 2026-10-15).

## Measurement (our own stores, 2026-10-15/16)

* **Pairs.** 135 `_ohlcv` files; 131 have a `_daily` sibling (no daily: BUD, DEO, HSBC, LVMUY).
  126 dailies are newer than their ohlcv; 1 ohlcv is newer (ISUS_LSE). Daily sidecar fields:
  80 `adjusted_close` (all `.US`, plus 0 non-US), 51 `close` (all non-US) — **0 `.US` raw**.
* **Agreement.** Over the last 3,300 overlapping bars, log returns agree on every bar to 1e-3 on
  111 of 131 pairs. The 20 disagreeing: INFY 55 bars, NTDOY 24, TTE 6, the rest 1–2 — dated
  dividend re-adjustments (AMGN 2021-02, HON 2018-09) or the frozen file's last bar (BTC
  2026-09-02, CHFSGD 2026-09-11: a bar still forming at the fetch, CL-62's shape).
* **The identity the rule leans on.** `adjusted_close == close` on EVERY bar of all 56 non-equity
  `_ohlcv` files (crypto, forex): for those classes raw IS adjusted.
* **The resolver on the live cache.** 126 stems move to a newer adjusted source
  (`ADJUSTED_NEWEST:_daily.csv`); 9 keep the `_ohlcv` file: the 4 with no daily, ISUS_LSE (ohlcv
  newer; daily raw on an equity, named ineligible), and 4 dead crypto series whose two files end
  on the same day (APT, POL, STX, TON — ties, where the rule equals the old order exactly).
* **The breadth effect** (effective rank of the hunted families, 3,300 bars, gross):

  | series | frozen file, frozen window | current file, SAME window | current file, current window |
  |---|---|---|---|
  | AMD | 8.5119 (to 2026-09-01) | 8.5119 | 8.5210 (to 2026-10-15) |
  | BTC | 8.4831 (to 2026-09-02) | 8.4830 | 8.5367 (to 2026-10-16) |

  The source swap moves the statistic by 0.0000 / 0.0001 on the same window; the window move is
  0.009 / 0.054. The frozen file bought the record nothing but staleness.
* **A dry record** (`tools/breadth.py record --as-of 2026-10-16`): `data_through` AMD 2026-10-15,
  BTC 2026-10-15; `series_source` names `AMD_US_daily.csv` chosen and `AMD_US_ohlcv.csv@2026-09-01`
  superseded. Never-fall HOLDS on all five.

## Simulation — `scripts/mc_cl259_adjusted_source.py`

400 drawn worlds per seed on seeds 11, 7 and the run day 20261016 (1,200 worlds): a synthetic
equity or non-equity stem with splits at drawn dates, an `_ohlcv` file frozen at a drawn bar
(adjusted for the splits known then), a `_daily` file current to the end with a drawn sidecar
field. Per seed 11: 51 ties, 87 raw-equity worlds, 153 non-equity, 148 with a split after the
freeze. Invariants I1–I8 (the gate's docstring): **0 fails on every seed**
(`artifacts/mc_cl259_adjusted_source_2026-10-16_run2.json`). Plants, each an alternative rule a
session might have built, on the same worlds (seed 11 of 400): `--plant-legacy-order` RED (I1 272,
I6 133); `--plant-newest-any` RED (I2 77, I3 70, I1 77); `--plant-silent-raw` RED (I5 87).

**Two of the gate's own checks were false and were found by RUNNING it, not by reading it:**

1. **I1 was defined relative to the legacy reader** ("never shorter-dated than legacy"), so the
   legacy plant could not fail it — it went RED through I6 alone. Rewritten to read against the
   WORLD: the chosen series ends where the newest adjusted candidate ends.
2. **I3 compared to a threshold instead of to the truth it had in hand.** "Any move over 5% at a
   split date is a fake split" tripped once in 1,200 worlds on a genuine 3.3σ day
   (`artifacts/mc_cl259_adjusted_source_2026-10-16.json`, seed 11, RED on I3 with the rule
   correct; kept as the record). Rewritten: the chosen return at a split date must equal the
   fully adjusted path's to 1e-6.
3. **A fourth plant was the control under another name.** "Adjustedness from the file name" and
   "legacy order" coincide on worlds where the `_ohlcv` file has rows (139 / 73 identical fails);
   R-24 forbids a twin that is the control renamed, and the same holds for a plant. Dropped.

## Break-test before adopting

| Check | Finding |
|---|---|
| reused holdout | none — the resolver fits nothing |
| hindsight labels | adjustedness is read from the file's own record at read time, never from the name or from what wins |
| small N per cell | 1,200 worlds; 87/75/78 raw-equity worlds per seed exercise the one branch that refuses |
| uncounted trials | none; the real leg is a measurement, not a selection |
| cost differences | the breadth statistic is gross of cost by R5 |
| a settled ruling it re-opens | R-A1 is addendum 286's engineering item, not a ruling; its PURPOSE (a split-corrected series) is kept; its file order rested on a false premise and is replaced by a record-read rule. R5 (ratified) and R-F77-1..4 (ratified) are untouched: the record's statistic, schedule and stale check are as they were |
| an existing module it duplicates | `cache_provenance.PREFERRED_SUFFIXES` is IMPORTED as the candidate set, not copied; `provenance.resolve_sidecar` and `split_records.applies_to` are called, not re-implemented; `held_book` and `measure_strategy_metrics` are deliberately NOT changed (CL-279) |

## Reconciliation — code, vault, research

* **Code** ran the old order on the breadth path and still runs it on the money path. **Vault**
  (CL-259's row) asked for "keeps it current or falls back to a current adjusted source, never
  silently to an unadjusted one" — the build is the second route, because nothing can keep a
  disposable one-off cache current except a fetch nobody wires. **Research** (A) says name the
  vintage; (B, the vendor) says the adjusted series is itself a moving vintage; the counter-source
  (pit_reconstructor) says vendor adjustment is retroactive by construction. **Why they disagreed:**
  R-A1 described a daily file the data layer had already stopped writing — a stale document about
  the code, which this estate has been bitten by before (CLAUDE.md, "Before treating a document
  claim as fact about the code, check the code").

**Agreement:** the three legs agree that the frozen file must stop winning and that the record
must name what it stood on. They DISAGREE on method — the point-in-time literature would rebuild
adjustment from raw prices and dated actions; this build keeps the vendor's adjusted close and
records the vintage — and the disagreement is settled by measurement: the same-window swap moves
the breadth statistic by ≤ 0.0001, so the PIT objection is a recorded limit, not a defect here.

## Classification

No HALT class: the breadth record gates nothing (R5's never-fall is a reading the next record
compares; no money, no venue order, no universe or compliance act, no amendment, no append-only
rewrite — the 2026-10-13 record is untouched and its frozen files stay on disk — no external
send, no new number in a decision path). The money-path readers ARE a decision-path change and
are CL-279, "Needs a ruling" YES.

## Readings

None self-resolved. The choice rule (newest adjusted; tie → `_ohlcv`) is **chosen a priori**: the
row's own remedy, with the tie-break fixed so a tie reads byte-identically to before. The
non-equity identity is **derived from data** (56 of 56 files). `STALE_DAYS` and R5 are unchanged.

## Limits, stated

* The vendor re-adjusts history, so a current `.US` daily file is a different vintage each day;
  the record names the vintage and the measured effect on the breadth statistic is ≤ 0.0001, but
  a reader of RETURNS at the bar level (not this record) would see INFY's 55 differing bars.
* The 2026-10-13 record predates `series_source` and `data_through`; it reproduces from the
  frozen `_ohlcv` files, which remain on disk unchanged. It is not re-read.
* An unreadable daily sidecar on a NON-equity is still treated as adjusted (nothing to adjust);
  on an equity it is UNKNOWN and ineligible — the asymmetry is deliberate and tested.
* The money path (`held_book`, `measure_strategy_metrics`, `PREFERRED_SUFFIXES`) still runs the
  old order: CL-279, F47, Hussain's to rule on the before/after.
