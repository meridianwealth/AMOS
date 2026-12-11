# R-CL1154 — a sidecar names the venue its bars came from (CL-1154, session A9)

Four steps, PROVISIONAL R-CL1154-1, option (b). amos-assistant, 2026-12-09 (Hussain: "get it done now"):
*"(b). Build it now, PROVISIONAL (R-CL1154-1)... Leave venue untouched in all 5,317 sidecars. Record (a) and (c) as
rejected options in the note, with your reasons."*

## 1. Step 1 — route, what exists, the gap, measured on our stores (session A9, 2026-12-09)

**Four-step: step 1 of 4**

**The claim** (audit V-107, register CL-1154): `data/BTCUSDT_1d_full.csv.provenance.json` carries `"venue": "kraken"`,
but the bars are Binance BTCUSDT daily klines (`legacy/apex_root_runners/consolidate_binance_daily.py`), and research
reads the file. A reader cannot tell the source venue from the label.

**Route (R4).**
- **Step 2, the failing thing's own docstring, answers what `venue` MEANS.** `adaptive_apex/replay/csv_replay_adapter.py`
  says `venue` "is the venue whose measured cost schedule the replay is priced against". At line 137:
  `self.venue = venue or self.provenance.venue`. And: "a caller may legitimately replay one venue's bars priced against
  another's schedule and that is a stated choice rather than a silent one".
- **Step 4, who consumes the value:**
  - `run_replay.py:34` builds `CSVReplayAdapter(csv_path=args.csv)` with no venue, so the field picks the cost
    schedule;
  - `bar_completeness.venue_for` is "The venue whose calendar closes this symbol's bar";
  - `freshness.py:163` picks the session calendar from a sidecar's `venue`;
  - `market_data.py:1085`: "kraken is the trading venue, not the data vendor".
- **Step 5, the store** (measured on the live tree, every `data/**/*.provenance.json`, 5,317 sidecars):
  - `venue` names the trading or calendar venue throughout: ibkr 1,924, kraken 1,175, fx 466, plus krx and tsx.
  - Where the data came from is free text in `source` (mostly eodhd).
  - **Exactly two files carry bars from a different EXCHANGE than their `venue`:** `data/BTCUSDT_1d_full.csv` and
    `data/btc_1m_march.csv`, both Binance BTCUSDT under venue "kraken".
- **Clause (a), two owners:** the label and the source text disagree about the exchange. That IS the finding. The
  label is right by the schema's meaning, and the schema has no field for the other fact.

**What exists (S3).** `SeriesProvenance` (`adaptive_apex/series/provenance.py`) has `venue` and `source`, and no field
for the bars' origin venue. Nothing reads `source` as data.

**Differential.**
- (A) The label is wrong: `venue` should read binance.
- (B) The schema lacks an origin-venue field, so a cross-exchange series is a silent choice.

What separates them: the five readers above take `venue` as the PRICING and CALENDAR venue. Under (A), replays of these
files would price at a schedule the registry does not have and raise. The evidence supports (B).

**The gap (R3).** No sidecar can say where its bars came from. A series traded on one exchange and priced at another is
silent, and the adapter's docstring requires it to be stated. In its absence, a Binance USDT series is read as Kraken
USD with nothing to tell a reader otherwise.

**Classification.** Engineering. No cost schedule, calendar, figure or universe moves under (b). Option (a) WOULD move
a cost path, and is rejected below.

**Pre-mortem.**
- A later sidecar from another exchange omits `data_venue`, and the silence returns. Mitigation: the field is read
  when present and never inferred. The two known cross-exchange files carry it.
- The statement is printed and not seen. Mitigation: it is an attribute of the adapter (`cross_venue`) that any
  record can carry.

## 2. Step 2 — graded sources on naming where data came from apart from where it is priced (session A9, 2026-12-09)

**Four-step: step 2 of 4**

| # | Source | Finding | Scope | Grade |
|---|---|---|---|---|
| 1 | W3C, PROV-O: The PROV Ontology, W3C Recommendation 2013 (https://www.w3.org/TR/prov-o/) | provenance records an entity's origin as its own relation (`prov:hadPrimarySource`, `prov:wasDerivedFrom`), apart from the entity's other attributes | a data-model standard, not a measurement | A (a W3C Recommendation; sells nothing) |
| 2 | ISO 10383, Market Identifier Codes (https://www.iso20022.org/market-identifier-codes) | a MIC identifies a trading venue; the venue a price was formed on is an identifier in its own right | the standard's registry page | A (an ISO standard; sells nothing) |
| 3 | Makarov & Schoar, "Trading and arbitrage in cryptocurrency markets", Journal of Financial Economics 135(2), 2020 (https://doi.org/10.1016/j.jfineco.2019.07.001) | **arguing the other way:** cross-exchange bitcoin price deviations are large in episodes and small outside them, so pricing one exchange's bars as another's is often close | 2017-2018 exchange data | A |

**What it settles.**
- Decide on A: origin is its own fact (rows 1 and 2). A single field cannot carry both where a price formed and where
  a series is priced.
- Row 3, arguing the other way: the price gap between Binance BTCUSDT and Kraken BTC-USD is usually small. So the label's
  practical cost is usually small too. But it is unbounded in episodes, and a reader cannot see which kind of bar they
  hold without knowing the origin. That supports naming it, not changing what it is priced at.

## 3. Step 3 — the options broken, and the recommendation (session A9, 2026-12-09)

**Four-step: step 3 of 4**

| Option | What it is | Breaks on | Carried |
|---|---|---|---|
| (a) rewrite `venue` to "binance" | the label names the origin | `csv_replay_adapter.py:137` takes the replay's cost schedule from it; the registry has no Binance schedule, so a replay of these files raises `CostScheduleAbsent` (or prices at a schedule we never measured); the freshness calendar moves; it contradicts 5,315 other sidecars' meaning; a cost path moving is a ruling | **REJECTED** |
| (b) add `data_venue` | `venue` unchanged; `SeriesProvenance.data_venue` optional and read when present; the two Binance files declare it; the replay STATES a cross-venue pricing | none found: no schedule, calendar or figure moves | **RECOMMENDED** |
| (c) rename `venue` to `pricing_venue` everywhere | the schema says what it means | a migration across 5,317 sidecars and every reader, far wider than the row; it renames a meaning nobody misreads except where origin differs, which (b) names | **REJECTED** |

**RECOMMENDATION: (b), PROVISIONAL R-CL1154-1.** amos-assistant relayed it on 2026-12-09 ("(b). Build it now,
PROVISIONAL"). It is self-resolved and awaits Hussain's confirm.

**What it does that the check does not require (R3):** any future cross-exchange series can declare its origin, and
the replay then says so on its record. The audit's one file is fixed, and so is the second file the measurement found
(`btc_1m_march.csv`), which the audit did not name.

**Break-test (the seven items).**
- Holdout, hindsight, small N: nothing is fitted.
- Uncounted trials: this is the first design.
- Cost differences: none move. `venue` is untouched, and the replay prices exactly as before.
- A settled ruling it re-opens: none. `venue`'s meaning, as R-TB-1's sidecar declares it, stands.
- An existing module it duplicates: none. `SeriesProvenance` is extended, not copied.
- What would overturn it: a reader that took `venue` as the origin. Step 1's route found none.

## 4. Step 4 — pre-registration, committed alone before the code lands (session A9, 2026-12-09)

**Four-step: step 4 of 4, the pre-registration.**

**What is built, and no more:**
- `SeriesProvenance.data_venue`, optional, read only when a sidecar declares it;
- `CSVReplayAdapter.cross_venue`: a stated line when `data_venue` differs from the venue the replay prices at, printed
  once;
- `"data_venue": "binance"` in `data/BTCUSDT_1d_full.csv.provenance.json` and `data/btc_1m_march.csv.provenance.json`;
- the first file's `source` writer path corrected to `legacy/apex_root_runners/consolidate_binance_daily.py`.

`venue` is untouched in every sidecar.

**Simulation leg (planted run):** tests/test_cl1154_data_venue.py
- **Plant:** a Binance-sourced sidecar priced at Kraken. It must load `data_venue == "binance"` with `venue` still
  "kraken". The adapter must price at Kraken and state the cross-venue choice.
- **Twin:** a sidecar whose bars come from its own pricing venue states nothing, and an old sidecar without the field
  loads with `data_venue` None.
- An explicit pricing venue is stated against the data venue too.
- RED on HEAD (the field and the statement are absent), GREEN after.
- **Unmoved:** the existing adapter and provenance tests (`tests/test_csv_replay_adapter.py`,
  `tests/test_series_provenance_and_alignment.py`, `tests/test_trusted_bar_count.py`) pass unchanged. No replay's venue
  moves.

**Agreement:** the code leg (five readers take `venue` as the pricing and calendar venue), the store leg (5,317
sidecars, only two cross-exchange) and the research leg (origin is its own relation; a venue code is its own
identifier) agree that origin needs its own field. They disagree only on how much the mislabel costs: Makarov & Schoar
say usually little, but unboundedly in episodes. That is why the build states the choice rather than moving the
pricing.

## 5. Step 4 results — the build and its planted run (session A9, 2026-12-09)

**Read against the pre-registration b80ee8bd (section 4).** Built as section 4 says, nothing more ~~(in the working
tree, landed after this note reads READY)~~ *(struck 2026-12-11, section 10: that build never landed; it was lost from the working tree uncommitted)*:
- `SeriesProvenance.data_venue`;
- `CSVReplayAdapter.cross_venue`;
- `"data_venue": "binance"` in the two Binance sidecars;
- the writer path corrected.

**The planted run.** `tests/test_cl1154_data_venue.py`, 3 tests:
- On HEAD's code: **3 failed** (the field and the statement are absent).
- On the build: **3 passed**.
- With the unmoved files `tests/test_csv_replay_adapter.py`, `tests/test_series_provenance_and_alignment.py` and
  `tests/test_trusted_bar_count.py`: **72 collected, 72 passed**.

**The two real files, read through the build:** `data/BTCUSDT_1d_full.csv` and `data/btc_1m_march.csv` load `venue`
"kraken" and `data_venue` "binance". Their replays price at Kraken as before, and now say so.

*Re-fetch of step 2's sources, 2026-12-09 (`tools/refetch_check.py`), dated note:* a first re-fetch read rows 1 and 2 as summaries only and could not fetch row 3 (its DOI only redirects; the NBER working paper w25426 returned 502). An in-place edit of rows 1 and 3 to point the checker at the PROV-O hadPrimarySource anchor and at the NBER page was refused as a rewrite of a committed step and is withdrawn; the rows stand as committed at c5a5bae0 and were re-fetched as they stand. None is VERIFIED verbatim, so none bears weight beyond what step 1's own route established on our code and stores. The decision rests on that route.

RULINGS: R-CL1154-1 (option (b)): PROVISIONAL, self-resolved, awaiting Hussain's confirm.

## 6. Step 4 — pre-registration, replicated with its gate (session A9, 2026-12-09)

**Four-step: step 4 of 4, the pre-registration, replicated.** `tools/ask_readiness.py` read section 4 NOT READY on G1:
it named no gate script, only the planted test. Section 5's run stands as a record, but it is not this
replication's result. The build is section 4's, unchanged and still uncommitted. This section adds only the gate.

**Gate:** `scripts/mc_cl1154_data_venue.py`, committed ALONE after this section and before the results.

**Seeds:** fixed 1154 and 20261209. Fresh: `--seed N` with N = 1209, stated here before any run.

**D1, seeded worlds:** 400 generated sidecars per seed, run through the shipped `load_provenance` and
`CSVReplayAdapter`:
- `venue` drawn from kraken, ibkr and coinbase;
- `data_venue` drawn from absent, the same as `venue`, and another venue;
- an explicit pricing venue passed in half of the cases;
- a `source` text that names Binance in a third of the cases.

**GREEN, every world:**
- the loaded `data_venue` equals the sidecar's declaration, or None when it declares none;
- the adapter's `venue` equals the explicit venue, else the sidecar's `venue` (it never moves);
- `cross_venue` is stated if and only if `data_venue` is present and differs from that pricing venue.

**Plants, each of which must turn D1 RED:**
- **P1:** a loader that drops `data_venue`, HEAD's behaviour.
- **P2:** option (a), the replay priced at the data venue.
- **P3:** a statement inferred from the `source` text instead of the field.

**D2, the real store:** every tracked `*.provenance.json` in this tree. GREEN:
- every one loads;
- `data_venue` is set on exactly `data/BTCUSDT_1d_full.csv.provenance.json` and
  `data/btc_1m_march.csv.provenance.json`, both "binance";
- each loads `venue` equal to that file's `venue` at the pre-registration commit b80ee8bd.

**Verdict:** GREEN only if D1 is GREEN on every seed, all three plants read RED, and D2 is GREEN. Anything else is RED.
A RED stops the landing.

**Unmoved:** as in section 4. The planted test `tests/test_cl1154_data_venue.py` and the three existing files pass.

## 7. Step 1 — corrected: the measurement was wrong, 767 cross-venue sidecars, not 2 (session A9, 2026-12-09)

**Four-step: step 1 again, a correction.** ~~measured 5,317 live sidecars: only BTCUSDT_1d_full and btc_1m_march carry
another exchange's bars~~ — **wrong.** Section 1's measurement found too few. This section re-measures it.

**How it was found:** sections 4 and 6 relied on that count. When I scoped the gate's real-store leg, the tracked
sidecars under `data/markets/` declared `venue` "kraken" and a Binance `source`. The count could not include those, so
I re-measured.

**Re-measured on the live store** (derived from data, `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data`, every
`*.provenance.json`, 2026-12-09): **767 of 5,317** sidecars name Binance in `source` and declare `venue` "kraken".

| Where | Source | Files |
|---|---|---|
| `data/cache/` | `binance-public-klines` | 539 |
| `data/cache/binance_ohlcv/` | `binance-public-klines` | 223 |
| `data/` | `BTCUSDT_1d_full.csv` and `btc_1m_march.csv` | 2 |
| `data/markets/real/` | `BTCUSDT_BINANCE_1d.jsonl` and `BTCUSDT_BINANCE_4h.jsonl` | 2 |
| `data/markets/regime/` | `ETH_USD_BINANCE_1d.jsonl` | 1 |

No other exchange names appear in `source` under a different `venue`.

**By file age:** 490 were written in the last day, 44 in the last week, 229 in the last 30 days, and 4 are older.

**The writer:** `adaptive_apex/data_vendors/market_data.py` `_completeness_sidecar`.
- The cache rows are written by the Binance intraday fetch (the `_completeness_sidecar(...)` call before
  `_write_companion`), with `source="binance-public-klines"`.
- The venue is set as `venue=_bc.venue_for(symbol) or "unregistered"`, and `bar_completeness.venue_for` quotes
  *"The venue whose calendar closes this symbol's bar"*. It returns "kraken" for every crypto symbol.
- The OHLCV companion copies that declaration (`declared = dict(completeness or {})`).
- The close sidecar's own `note` already says *"RESEARCH data only — execution venue and costs stay on the registry's
  Kraken schedule"*, but in free text that no reader parses.

**The minute-bar writer** (`series/minute_bars.py`) writes no `venue` and is not a provenance-schema sidecar. It has
no label to contradict, so it is out of scope.

**The gap, restated:** no field names where the bars came from, AND the one writer that fetches another exchange's
bars writes none. Fixing two hand-made files leaves 765 files silent, and leaves every refetch writing new ones.
Section 3's recommendation is re-scoped in section 8. Sections 5 and 6 stand as records of the earlier scope.

**LEARN (drill step 23):** step 10 (measure on our stores) was done on a name pattern. It should have read the
`source` field of every sidecar, which is what the re-measure did.

## 8. Step 3 — re-scoped on section 7's corrected count, and the recommendation (session A9, 2026-12-09)

**Four-step: step 3 again, after the corrected step 1.** Section 3 rejected options (a) and (c), and those rejections
stand: 767 files make (a) and (c) wider still. What changes is (b)'s reach.

| Option | What it is | Breaks on | Carried |
|---|---|---|---|
| (b1) two files only, sections 4 and 6 | `data_venue` on two hand-made sidecars | leaves 765 sidecars silent, and the Binance fetch keeps writing new ones on every refetch: it is scoped to the audit's one file, which R3 calls the check, not the gap | **REJECTED** |
| (b2) the writer and the five hand-made files | `_completeness_sidecar` takes an explicit `data_venue` argument, and the Binance intraday fetch passes "binance". The OHLCV companion copies the declaration, as it already copies the rest. The five tracked hand-made files declare it. `venue` is untouched everywhere. | the 762 live cache sidecars stay silent until their next refetch; 490 were rewritten in the last day and 4 are older than 30 days | **RECOMMENDED** |
| (b3) (b2) plus a one-off backfill of the 762 live cache sidecars | a session rewrites live cache sidecars | it writes a live store under the cache-pair protocol while the loops read it, for files that are disposable by design (addendum 132) and refetched on their own schedule; it adds a live-store mutation to a labelling fix | **REJECTED** |

**RECOMMENDATION: (b2), PROVISIONAL R-CL1154-1.** It is (b) of section 3 with the writer in scope. It is
self-resolved, awaits Hussain's confirm, and has been sent to amos-assistant.

**Not inferred from `source`.** The argument is explicit at the one call site that knows it fetches Binance. A
`source` string is never parsed into a venue, which is R-TB-1's posture and plant P3's target.

**What it does that the check does not require (R3):** the declaration is made where the bars are fetched. Every
refetch carries it forward, with no list of files to maintain.

**Break-test (the seven items).**
- Holdout, hindsight, small N: nothing is fitted.
- Uncounted trials: this is the second scope of one design. (b1) is recorded in sections 4 to 6, and is not counted as
  a result.
- Cost differences: none. `venue` is untouched, so the replay's schedule, the freshness calendar and the completeness
  calendar read exactly as before.
- A settled ruling it re-opens: none. The cache notes' own *"execution venue and costs stay on the registry's Kraken
  schedule"* is what `venue` keeps saying.
- An existing module it duplicates: none. `_completeness_sidecar` is extended in place.
- What would overturn it: a strict reader that refuses unknown sidecar keys. `provenance_from_text` reads extras
  optionally, and the gate's writer leg loads the written sidecar back through it.
- Residual noise: `CSVReplayAdapter` prints one line per construction on a cross-venue file. That is the stated
  choice the adapter's comment requires, and it is printed once per adapter, not once per bar.

## 9. Step 4 — pre-registration of (b2), with its gate (session A9, 2026-12-09)

**Four-step: step 4 of 4, the pre-registration for section 8's recommendation.** It supersedes sections 4 and 6, whose
scope (b1) was rejected in section 8. Committed ALONE, before the gate and before any code of (b2) lands.

**What is built, and no more:**
- `SeriesProvenance.data_venue`, optional, read only when a sidecar declares it (as section 4);
- `CSVReplayAdapter.cross_venue`, the stated line (as section 4);
- `market_data._completeness_sidecar(..., data_venue=None)`: when the argument is given, the written declaration
  carries `"data_venue"`. The Binance intraday fetch passes `data_venue="binance"`, and the OHLCV companion inherits
  it through the declaration it already copies;
- `"data_venue": "binance"` in the five tracked hand-made Binance sidecars:
  - `data/BTCUSDT_1d_full.csv.provenance.json`
  - `data/btc_1m_march.csv.provenance.json`
  - `data/markets/real/BTCUSDT_BINANCE_1d.jsonl.provenance.json`
  - `data/markets/real/BTCUSDT_BINANCE_4h.jsonl.provenance.json`
  - `data/markets/regime/ETH_USD_BINANCE_1d.jsonl.provenance.json`
- the first file's writer path corrected (as section 4).

`venue` is untouched everywhere. No live cache sidecar is rewritten.

**Gate:** `scripts/mc_cl1154_data_venue.py`, committed ALONE after this section and before the results.

**Seeds:** fixed 1154 and 20261209. Fresh: `--seed 1209`, stated here before any run.

**D1, seeded worlds:** 400 sidecars per seed through the shipped `load_provenance` and `CSVReplayAdapter`:
- `venue` drawn from kraken, ibkr and coinbase;
- `data_venue` absent, the same as `venue`, or another venue among kraken, ibkr, coinbase and binance;
- an explicit pricing venue in half of the cases;
- a `source` naming Binance in a third of the cases.

**GREEN, every world:**
- the loaded `data_venue` is the declaration, or None when there is none;
- the adapter's `venue` is the explicit venue, else the sidecar's `venue`;
- `cross_venue` is stated if and only if `data_venue` is present and differs from that pricing venue.

**D2, the writer:**
- `_completeness_sidecar` on seeded crypto series (the same seeds; `BTC-USD.CC`; intervals 15m and 1h), called with
  `data_venue="binance"`, writes `data_venue` "binance" and `venue` "kraken", and that declaration loads back through
  `provenance_from_text` with the same two values;
- called without the argument, it writes no `data_venue`;
- the Binance intraday fetch's own call passes `data_venue="binance"` (read from its source with `inspect`).

**D3, the tracked store:** every tracked `data/**/*.provenance.json`:
- each loads;
- `data_venue` is "binance" on exactly the five files above, and on no other;
- each `venue` equals that file's `venue` at b80ee8bd.

**Plants, each must turn its leg RED:**
- **P1:** a loader that drops `data_venue`, HEAD's behaviour (D1).
- **P2:** option (a), priced at the data venue (D1).
- **P3:** a statement inferred from `source` instead of the field (D1).
- **P4:** the writer ignores its argument (D2).

**Verdict:** GREEN only if D1, D2 and D3 are GREEN on every seed and all four plants read RED. Anything else is RED,
and a RED stops the landing.

**Unmoved:**
- `tests/test_csv_replay_adapter.py`, `tests/test_series_provenance_and_alignment.py` and
  `tests/test_trusted_bar_count.py` pass unchanged;
- the market-data and bar-completeness tests the focused set selects pass;
- `tests/test_cl1154_data_venue.py` (plant, twin, explicit venue) stays RED on HEAD and GREEN after.

## 10. Step 4 results — (b2) landed, its planted run and its gate of record (session A9, 2026-12-11)

**Read against the pre-registration a03213c4 (section 9) and the gate ecb017c3.** F281 was re-handed to A9 on
2026-12-11 by amos-assistant, to land the parked build after comparing it with session A3's rebuild.

**The comparison, and what it found.** A9's own build (section 5's, then widened toward section 9) was held
uncommitted in wt-A9. On 2026-12-11 wt-A9 was clean and no commit on any ref has ever carried `data_venue`
(`git log --all -S data_venue -- adaptive_apex tests`, empty). That build is lost; there was nothing to compare against.
Session A3 had rebuilt (b2) to section 9's text in wt-A3 (plant 10/10, gate GREEN). Its patch was read hunk by hunk
against section 9 and landed unchanged at **c4353c67**, on bbf70ca2:
- `SeriesProvenance.data_venue`, optional, None when undeclared. A declared value that is not a non-empty string is
  refused (`ProvenanceMalformed`): a declared field naming nothing would read as a declaration nobody made;
- `CSVReplayAdapter.cross_venue`: the stated line when `data_venue` differs from the venue the replay prices at,
  printed once per adapter, None otherwise. `self.venue` is computed exactly as before;
- `market_data._completeness_sidecar(..., data_venue=None)` writes `data_venue` only when given. The Binance intraday
  fetch in `get_bars` passes `data_venue="binance"`; `_write_companion` inherits it through the declaration it copies;
- `"data_venue": "binance"` in the five tracked hand-made Binance sidecars, and the first file's writer path corrected to
  `legacy/apex_root_runners/consolidate_binance_daily.py`.

`venue` is untouched everywhere. No live cache sidecar is rewritten ((b3) stays rejected). The 762 live cache sidecars
gain the field on their next refetch. A3's own section 10 text, in wt-A3, is not taken; this section replaces it.

**The planted run.** `tests/test_cl1154_data_venue.py`, 10 tests (plant, twin, explicit venue, never-from-source,
three refused declarations, the writer, the call site and companion, the five tracked files):
- on HEAD bbf70ca2's code: **10 failed**;
- on the build: **10 passed**;
- with `tests/test_csv_replay_adapter.py`, `tests/test_series_provenance_and_alignment.py`,
  `tests/test_trusted_bar_count.py`, `tests/test_binance_series_provenance.py` and
  `tests/test_single_history_channel.py`: **118 collected, 118 passed**.

**The gate of record** (`py -3.14 scripts/mc_cl1154_data_venue.py --seed 1209 --record` on c4353c67; record
`artifacts/mc_cl1154_data_venue/run_seeds_1154_20261209_1209.json`):
- D1, 400 worlds per seed: 0 wrong on 1154, 20261209 and the fresh 1209;
- D2, 20 writer calls per seed: 0 wrong; `get_bars` passes it;
- D3: 9 tracked sidecars, all load, `data_venue` binance on exactly the five, `venue_moved` empty;
- plants: P1 RED (268 / 259 / 270 wrong), P2 RED (165 / 168 / 159), P3 RED (184 / 177 / 182), P4 RED (20 / 20 / 20).
- **VERDICT: GREEN, 4 of 4 plants RED.**

**Scenario coverage against the research (drill step 13).** Row 1 (origin as its own relation): D1 and D2 read the
field, never `source` (P3 RED). Row 2 (a venue is its own identifier): `venue` never moves (P2 RED, D3 `venue_moved`
empty). Row 3, arguing the other way (cross-exchange deviation small outside episodes): the build moves no price and no
schedule; it states the choice, so an episode is visible on the adapter's record and nothing is re-priced on a guess.

**Agreement:** the code leg (section 1's readers take `venue` as the pricing and calendar venue, unmoved by the build),
the store leg (section 7's 767 cross-venue sidecars: 762 from the one writer that now declares the origin, 5 tracked
files that now carry it) and the research leg (origin is its own relation; a venue code is its own identifier) agree.
They disagree only on the cost of the old silence: Makarov and Schoar say usually small, unbounded in episodes. That is
why the build names the origin and states it, and moves no pricing.

**LEARN (drill step 23):** section 5 recorded a build as done while it lived only in a working tree, and the tree
lost it. The step skipped was drill step 20 (commit) before step 19's record claimed the build. Section 5's
parenthetical is struck for this reason.

RULINGS: R-CL1154-1 (option (b2)): PROVISIONAL, self-resolved by A9, awaiting Hussain's confirm via amos-assistant.

## 11. Break test (step 14), registered (session A9, 2026-12-11)

### Break test F281-PROVENANCE-VENUE-LABEL#1
- attack the check's own claim :: the audit's check is one file's label; `scripts/mc_cl1154_data_venue.py` D1 (400 seeded worlds a seed) and D2 (the writer) test the mechanism beyond that file, and plant P3 (origin inferred from `source` text) reads RED in `artifacts/mc_cl1154_data_venue/run_seeds_1154_20261209_1209.json`
- include files I did not write :: the build's code is session A3's rebuild (c4353c67); `tests/test_csv_replay_adapter.py`, `tests/test_series_provenance_and_alignment.py`, `tests/test_trusted_bar_count.py`, `tests/test_binance_series_provenance.py`, `tests/test_single_history_channel.py` (others' tests): 118 collected, 118 passed with the build
- vary the world size :: section 7's measurement over all 5,317 live sidecars (ffccdf82), and the gate over three seeds (1154, 20261209, fresh 1209), `artifacts/mc_cl1154_data_venue/run_seeds_1154_20261209_1209.json`
- try the obvious fix and show it is wrong :: the obvious fix, rewriting `venue` to binance (option (a)), is plant P2 of `scripts/mc_cl1154_data_venue.py`: RED, 165 / 168 / 159 worlds priced at the wrong venue
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --run` on the build's nine paths: 983 collected, 981 passed, 2 skipped; live lane 5 collected, 5 passed
- reproduce on the unchanged code first :: `tests/test_cl1154_data_venue.py` 10 failed on bbf70ca2's code (the build's code and data reverse-applied), 10 passed at c4353c67
- walk it on the AST, not on a string :: NOT PERFORMED (the call-site check, the gate's D2 and the test of `get_bars`, reads the function's source text through `inspect`, not its AST)
