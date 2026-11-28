# R-F29 — a judged trial names the bytes it was scored on, and the cache keeps the record of every vintage it served

*Cluster F29-RESTATED-CACHES, fault CL-120 (logged 2026-10-07 by the F23 fold, addendum 615, from
CL-64's triangle). Session prod-2f (the same session after `/clear`; its F72 fold is addendum 749),
2026-10-16. Module `adaptive_apex/series/fingerprint.py` (new); writers `adaptive_apex/data_vendors/market_data.py`
`_publish` (every cache sidecar) and `scripts/loop_background.py` `judge_survivor` (every judged row) and
`prepare_instrument` (the source block); reader `scripts/restated_trials.py` over `fingerprint.verdict_for_row`;
gate `scripts/mc_f29_restated_caches.py`; tests `tests/test_f29_restated_caches.py`.*

## §0 — Pre-registration (written before the gate ran, 2026-10-16)

**The gap.** A judged row carries no identity of the series the judge scored, the trial pool carries none,
and the cache file is rewritten WHOLE on every refresh, so the bytes a verdict stood on are gone the day
after it was written and nothing can say whether today's file is the series a verdict stood on.

**The rule.** (1) Every cache publish writes a CONTENT digest of the CSV text and a digest per calendar
year of bars into the sidecar, and appends one row to a per-cache vintage ledger naming the digest and
which year-blocks changed against the previous vintage. (2) Every judged row carries a `data` block: the
digest of the series AS CONSUMED by the judge (after the trusted-prefix cut and the on-read split
adjustment), its bar count and span, and the SOURCE file's content digest and `fetched_on`. (3) The
held-out batch trial's registration basis carries the consumed digest, so the identity is on the pool
BEFORE the holdout statistic exists. (4) A reader classifies a judged row against the cache it would
read today: SAME, EXTENDED (the history it read is unchanged, new bars only), RESTATED (a year the judge
read differs — BACK_ADJUSTED where every block up to a year differs, CORRECTED where isolated blocks
differ), UNRECORDED (a row written before this fold) or ABSENT (no cache). It RECORDS and never refuses.

**The adoption rule.** The locator is adopted only if, on planted vintages, a bar correction is located to
its year and no other, a back-adjustment is classed BACK_ADJUSTED with its last changed year, and an
extension alone reads EXTENDED — each at 0 fails on every seed. The four plants (date-as-key, size-as-key,
whole-digest-only, last-bar-as-key) must each go RED on at least one invariant. Two process runs must be
byte-identical on the fixed seeds.

**The measurement feeding the open question (whether a restated trial is re-judged — Hussain's, per the
row).** On the real cache's back-adjusted pairs (`_ohlcv` fetched 2026-09-02 against `_daily` fetched
2026-10-15/16 — two vintages of one series), for each family the loop hunts, the development-window
direction screen and the candidate's dev Sharpe are computed on both vintages over the common window.
**Prediction, fixed before running:** fewer than 10% of (pair, family) cells flip the direction verdict,
because the vendor's dividend adjustment rescales all history before an ex-date and so changes the
log-return series at that one bar only; a flip rate above that would say restatement moves verdicts and
the re-judgement question is urgent. Recorded whichever way it comes out; no threshold gates anything.

**What is NOT built, stated beforehand:** no re-judgement (the row says it is its own question), no gate
in the holdout discipline (a decision-path change, HALT class), no retention of old bytes (the cache is
disposable by ruling, addendum 132; the ledger keeps digests, not bars).

## Gap

CL-120 (verbatim): *"A judged trial carries no fingerprint of the bytes it was scored on, while the `.US`
caches it read are back-adjusted and restated on every refresh."*

**What the estate does in the gap's absence.** `scripts/loop_background.py` `prepare_instrument` fetches
each series through `get_bars` and, under `--continuous` (the daemon's mode, `scripts/daemon_manager.py`
`LOOPS["creation"]`), passes `refresh=True` whenever the cache's last bar is older than today
(`:2945-2952`). `market_data.get_daily` on refresh re-fetches the vendor's whole history and `_publish`
overwrites the CSV and its sidecar in place (`:291-321`, `:183-196`). The judged row (`judge_survivor`,
`:1712-1770`) carries `run_on`, the F09 `record` block with `data_as_of` (the newest bar's DATE) and the
F10 `cost` block — no identity of the series. The trial pool's `RECORD_FIELDS` is closed and carries
none. So: the bytes a verdict was scored on are overwritten the next trading day; a date is not an
identity (MO.US: the 1990-01-02 adjusted close reads 1.9844 in the 2026-09-02 fetch and 0.0277 in the
2026-10-15 fetch, a factor of 72, with the same last-bar DATE semantics); and the holdout discipline
(`holdout_discipline.decide`) compares a cell's reads across vintages without being able to say so.

**What the build does that the check does not require (R3).** The check is "a judged row has a hash".
The build (a) puts the identity on every cache sidecar at the WRITE, so every reader — the breadth record,
T0, the held book, cache_provenance — can read it, not only the creation loop; (b) keeps a vintage ledger
that LOCATES a restatement by year without keeping bytes, so "what changed since this row was judged" is
answerable after the file has been overwritten; (c) records on each judged row how many of the cell's
prior reads stood on another vintage, which the holdout discipline's reader can consult without the gate
changing; (d) distinguishes BACK_ADJUSTED from CORRECTED from EXTENDED, which the row's remedy ("a content
hash per series per trial") cannot.

## Route (R4, in order)

1. **Our own cached data.** `scripts/f23_race_triangle.py` `measure_restatement()` re-run 2026-10-16 on
   this tree, without writing its artefact: **40 of 74** `.US` pairs fetched on two days differ on shared
   history — **22 back-adjusted** (max shift 98.502%, MO.US; then NTDOY 27.812%, TTE 4.133%, CVX 3.14%,
   ATEYY 2.147%, HON 1.269%; median 0.019%), 18 bar corrections only. The row's figure (25 of 62, 12
   back-adjusted, max 4.133%) was true on 2026-10-07 and is now LARGER on every count.
2. **The failing thing's own docstring.** `market_data.py`: *"the vendor is the source, disk is a cache ...
   DISPOSABLE ... the file that exists is an artifact of the fetch, never the source."* It describes a
   cache, and says nothing about identity — the gap is in what it does not claim.
3. **Provenance and its scope.** The sidecar carries `fetched_on`, `bars`, `first`, `last`, the R-TB-1
   schema and the completeness declaration (L04). No content hash anywhere: searched `content_hash`,
   `series_hash`, `series_digest`, `bytes_hash`, `data_fingerprint`, `series_fingerprint` over
   `adaptive_apex/`, `scripts/`, `tools/` — 0 hits; `sha256`/`hashlib` in `series/`, `data_vendors/`
   — 0 files. `tools/capability_inventory.py --check fingerprint` returns six modules, none a series
   fingerprint; `--check data_hash` returns one, `scripts/record_kc4_decomposition.py` — the library
   runner's file-level hash (name, size, bytes), the estate's working pattern.
4. **Who consumes the value.** The judged row is read by the tester intake (`testing/intake.py`
   `ledger_status`, `spec_hash_from_pool`), the holdout discipline (`read_prior`), the judgement record
   and the health estate; none can ask which bytes it stood on. T0 (`testing/t0_parity.py`) detects a
   DATA REVISION as a signal flip in the last 30 bars — after intake, signal-level, window-limited; it
   cannot see a re-based history under a judged Sharpe.
5. **The store that records what happened.** `data/backtests/**/post_test.jsonl`: 1,369 rows, 778 with
   `data_snapshot_hash` empty (the row's figure HOLDS exactly). `data/loop_state/bg_passes.jsonl` 23 rows
   and `bg_failures.jsonl` 5,462 rows: the key is absent on every one (12 and 1,974 on US instruments).
   `data/trials/kc4_pool.jsonl`: 169,417 rows, no field for it.
6. **The ledger.** Addendum 615 logged it; addendum 748 (F13, CL-259) measured the two files as "two
   VINTAGES, not two methods" and bounded the breadth statistic's move at ≤ 0.0001 on the same window;
   addendum 751 (CL-279) ruled the money-path readers onto the newest adjusted source. Nothing records
   which vintage a judged row stood on.
7. **External research** — below.

## Differential — what else could explain an unreproducible judged row

| Candidate | Read | Verdict |
|---|---|---|
| the series is the same and the CODE moved (the judge, the family rule, the cost) | the judged row carries no `code_hash` either, but the loop's `record.run_id` names the run and the ledger dates every judge change; the F23 triangle holds the SERIES fixed by stem and still finds 40 of 74 differing | not this cluster's mechanism; a code change would move every instrument, a restatement moves one |
| only the newest bar differs (CL-62's still-forming bar) | the triangle's `shift` is the median ratio over the first 250 common bars against the last 20; a last-bar change leaves it at 0 | refuted for the 22 back-adjusted pairs; it is the 18 "corrections" shape on some |
| the on-read split adjustment (F70) changes what the loop consumes between two reads of the SAME file | `_split_adjusted` returns None for a `.US` daily series on `adjusted_close`; records are read from the cache only | refuted for `.US` dailies; true in principle for a non-US equity whose split records are refetched — which is why the CONSUMED digest is recorded beside the SOURCE digest |
| `fetched_on` already identifies the vintage | two fetches on one day can differ (the vendor recomputes on every dividend, and a refetch within a day after an ex-date differs); a refetch overwrites the sidecar so the old `fetched_on` is lost with it | refuted as an identity; kept as a date |

## Pre-mortem — how this could be wrong a year from now

1. The digest is over the CSV TEXT and a formatting change (float repr, line endings) rewrites every
   digest without a value changing. **Guarded**: line endings are normalised before hashing and the
   consumed-series digest hashes parsed `(date, repr(float))`; a float that parses equal hashes equal
   (test). A vendor that changes the number of decimals WILL read as a restatement of the text — stated
   as a limit; the consumed digest does not move for it.
2. The vintage ledger grows without bound. **Bounded**: one row per publish, carrying only the year-blocks
   that CHANGED against the previous row (an extension carries one block); measured size in §Measurement.
3. A judged row's `data` block is read as a gate by a later session. **Guarded**: the reader's verdicts are
   recorded, never refused; the holdout discipline is untouched (test pins that `decide` has no new input).
4. The year-block locator reads a back-adjustment that happens to fall at a year boundary as CORRECTED.
   **Measured** in the gate: events are drawn uniformly, so some fall on boundaries; the classification
   rule is "every block before the event's year differs AND every block after is the same".
5. A restatement is located but nobody acts. **Stated**: whether a restated trial is re-judged is the
   row's own "its own question" — raised for Hussain in the hand-off with the measurement that bears on
   it, not resolved here.

## Classification

Engineering. No money moves, no venue order, no universe or compliance change, no amendment, no
append-only rewrite, no external send. **No new number in a decision path**: the judged row gains a
RECORDED block; `final`, the doors, the holdout discipline and the pool's count are unchanged (pinned by
tests). The one decision this bears on — re-judging a restated trial — is named by the row as a separate
question and is raised, not taken.

## Research, graded

| Grade | Source | What it says (quoted) | How it shapes this build |
|---|---|---|---|
| A | Ljungqvist, Malloy & Marston 2009, *Journal of Finance* 64(4) "Rewriting History" (PDF read in full, 26 pp.) | *"between 6,580 (1.6%) and 97,582 (21.7%) of matched observations are different from one download to the next ... These changes are nonrandom ... and affect trading signal classifications and back-tests"*; *"Our analysis is based on comparisons of seven snapshots of the entire I/B/E/S ... database"*; *"programs that adjust for broker mergers ... typically need updating after every fresh download"* | a vendor's history is a sequence of VINTAGES; a result is reproducible only against the snapshot it stood on — which is what the digest and the vintage ledger make nameable without keeping the snapshot |
| A, the other way | the same paper: *"back-tests done using the 2004 data instead of the historically more accurate 2007 data would significantly understate the profitability"*; and Croushore 2011, *JEL* 49(1): *"The best overall measure of the 'truth' may be the latest available data"* (quoted in `research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md`) | a LATER vintage can be the better one, so pinning a verdict to its old bytes is not the answer either — the build records the identity and locates the change; it does not freeze the cache or refuse the new vintage |
| A | Sandve, Nekrutenko, Taylor & Hovig 2013, *PLoS Comput Biol* 9(10) e1003285, Rule 1: *"Whenever a result may be of potential interest, keep track of how it was produced"* and *"every detail that may influence the execution of the step is recorded"*; Rule 5: *"As a minimum, archive any intermediate result files"* | the identity of the input is a detail that influences the result; where the input itself cannot be archived (a disposable cache by ruling), its digest and the located change are the minimum record |
| B | EODHD's own documentation, "API for historical data and volumes" (vendor, selling the feed; fetched 2026-10-16): *"Adjusted closes are recomputed, not stored"*; *"Every new dividend re-scales the whole history behind it, so the adjusted_close for a day in 2024 is a different number this month than it was last month"*; *"Never treat an adjusted close as a stable key"*; *"never compare a cached one against a fresh one to detect a data change"*; *"re-download the series rather than patching the tail onto it"* | the mechanism is BY DESIGN and continuous, so a differing digest is a RESTATEMENT, never by itself a defect claim — the reader classes it and refuses nothing; and the whole-file refetch is the vendor's own instruction, so the fix is identity at the write, not a different fetch |
| B | `scripts/record_kc4_decomposition.py` `data_hash` (this estate, addendum of 2026-08-26): name, size and bytes per file, 16 hex | the working pattern; extended here with per-year blocks because a whole-file digest can say THAT a vintage differs and never WHERE |
| E | whether a RESTATED judged row's verdict survives re-judgement on the new vintage, at the loop's own doors — the question the row names as Hussain's; the direction-screen flip rate measured below is its first evidence | pre-registered above; not built |

## Reconciliation — code, vault, research

The CODE refreshes whole files and records a date; the VAULT ruled the cache disposable (addendum 132)
and ruled that completeness is declared at the write (R-TB-4, L04) — the sidecar is already the place a
declaration about a cache file lives; the RESEARCH says the vendor's history is a vintage sequence that
is recomputed by design (B) and that a result is reproducible only against its snapshot (A), while the
newest vintage may be the truer one (A, the other way). They disagree only on what to DO with a
difference: the vendor says do not read it as a change, the finance literature says it changed the
back-tests. Reconciled: record the identity at the write and on the verdict, locate the change, refuse
nothing, and hand the "re-judge?" decision up with the measurement.

**Agreement:** the three legs agree that a judged result needs the identity of its input on the record
and that the cache's overwrite is the mechanism that destroys it; the research legs disagree on whether an
old vintage should be preserved or superseded, and the build takes neither side — it records and locates.

## Measurement (our own stores, 2026-10-16)

All derived from data on this tree, read-only, recorded in
`artifacts/mc_f29_restated_caches_2026-10-16.json` under `real`.

- **The two vintages the cache already holds, located by the shipped rule** (`real.pairs`): 74 `.US`
  pairs fetched on two days (`_ohlcv` 2026-09-02 / 09-22 against `_daily` 2026-10-15 / 16) —
  **33 EXTENDED** (the history the older fetch held is unchanged), **32 BACK_ADJUSTED**, **8
  CORRECTED**, **1 RESPANNED**. Of the 32 back-adjustments, the changed prefix runs `through` 2026 on
  most (every year block differs: a dividend or methodology change in the six weeks between the fetches
  re-scaled the whole history, exactly the vendor's documented shape), and through 1993, 2020, 2022 or
  2025 on the rest. The triangle's ratio test counted 22 back-adjusted; the year-block locator counts
  32 because it also catches a re-scale whose early/late ratio shift is below the triangle's 1e-6 line.
- **The judged rows** (`scripts/restated_trials.py`): 5,485 rows, **5,485 UNRECORDED** — every row on
  the stores predates this fold; the reader can say nothing about them, and says so rather than
  guessing from `data_as_of`. The first rows written by the loop on this code will read SAME or
  EXTENDED until the next restatement, then RESTATED with the year.
- **The pre-registered flip measurement** (`real.flips`; §0's prediction: fewer than 10% of (pair,
  family) cells flip the direction screen): over the 32 back-adjusted pairs and the 28 families in
  `rs.GRIDS`, **704 cells scored on both vintages** (192 (pair, family) cells skipped because the
  family needs an auxiliary series the pair does not supply); ~~**20 flipped the direction screen —
  2.84%**; 24 flipped the sign of the dev Sharpe; |ΔSharpe| median 1.4e-5, p90 0.025, max 0.82.
  **The prediction HELD.** The flips are not spread evenly: `macd` 7 of 20, then `dead_cat` 2, and
  one each in eleven families. A re-scale of all history before an ex-date changes the log-return
  series at one bar, so a rule that keys on price LEVELS across that bar (macd's EMAs straddling the
  event) can flip; a rule keyed on returns does not.~~ *(Struck 2026-10-16, same session — a
  measurement ARTEFACT, found by prod-8a: `scripts/run_specifications.py` `_ema` caches by
  `(id(series), n)` with no invalidation, so a freed list whose id is recycled is served the OLD
  series' EMA. Every one of macd's 7 flips was that. The gate now clears the cache before each
  scoring; the record is `artifacts/mc_f29_restated_caches_2026-10-16_run2.json`.)* **Corrected:
  13 flipped the direction screen — 1.85%**; 13 flipped the sign of the dev Sharpe; |ΔSharpe| median
  1.3e-5, p90 0.010, max 0.82; `macd` 0, `dead_cat` 2, one each in eleven families. **The
  prediction HELD, on both records.** The explanation the struck sentence gave for macd was a story
  fitted to an artefact, and is withdrawn with it; what remains is that a re-scale of all history
  before an ex-date moves the log-return series at one bar, and most rules do not notice. Whether a
  flipped cell is re-judged is the row's own question and is raised, not taken.
- **The ledger row's size**: a 1990–2026 daily series publishes a vintage row of about 1,170 bytes
  (37 year blocks); a live refresh adds one row per publish per series, so the ledger grows by the
  number of refreshes, never by the number of bars.
- **Station 1's own figures**, re-measured: 40 of 74 pairs differ on shared history by the triangle's
  test (the row said 25 of 62); 778 of 1,369 post-test rows with no snapshot hash (the row's figure
  holds exactly); 0 of 5,485 judged rows and 0 of 169,417 trial rows with any identity.

## Simulation — `scripts/mc_f29_restated_caches.py`

400 drawn worlds per seed on the fixed seeds 29 and 120 and the run day 20261016 — each a daily series
over 3–10 calendar years published TWICE through the real `market_data._publish` into a temporary
cache (so the sidecar and the vintage ledger are the real writer's), the second publish drawn from the
five shapes (SAME, EXTENDED, BACK_ADJUSTED, CORRECTED, RESPANNED), half the restatements combined with
an extension, a fifth of the refetches on the same calendar day as the first.

- **GREEN: I1–I8 at 0 fails on all 1,200 worlds** (seed 29: 88 / 82 / 77 / 75 / 78 by shape; seed 120:
  72 / 73 / 86 / 82 / 87; the run day: 80 / 93 / 60 / 86 / 81). Two process runs on each fixed seed
  gave identical counts and fails.
- **Four plants, each RED** on seed 29 (200 worlds): `--plant-date-key` fails I1 39, I2 43, I3 41, I4
  32, I5 39 and **I7 28** (a same-day refetch of a restated series reads SAME); `--plant-size-key`
  fails I1/I2/I3/I5 and **I7 28** (a re-scale that keeps the byte length reads SAME);
  `--plant-whole-only` fails I1 39, I2 43, I3 41, I5 39 (every difference seen, none located; I7 0 —
  it never calls a differing series SAME, which is exactly what it can and cannot do);
  `--plant-last-bar` — the identity the judged row effectively carried before this fold, its
  `data_as_of` — fails **I7 121**: every restatement without an extension reads SAME, and every one
  with an extension reads EXTENDED.
- **The invariant that was wrong first, found by running.** The first draft of the reader compared the
  last shared year's block against ALL new bars of that year, so an extension inside the old's last
  year read as a change to it (the `EXTENDED` world read `RESTATED`); the comparison now truncates the
  new bars at the old's last date before comparing. And the reader's "digests differ, no blocks" branch
  first returned `UNREADABLE` when the sidecar carried no `last` — a verdict about the reader, not the
  series; it is now `DIFFERS`, a named verdict meaning seen-but-unlocated.
- **Measured and stated, not hidden**: at year granularity a correction confined to the FIRST shared
  year and a back-adjustment through that year are the same evidence; the locator says
  `BACK_ADJUSTED` and sets `ambiguous` so no reader mistakes the kind for a certainty.

## Break-test before adopting

| Check | Finding |
|---|---|
| reused holdout | none: nothing here reads a holdout; the judged row's `data` block is computed from the series handed in and records; the holdout discipline's signature is pinned unchanged |
| hindsight labels | none: the identity is of the input, computed before the batch trial is registered (`judge_survivor` source pin) |
| small N per cell | the gate: 1,200 worlds over three seeds, 60–93 per shape per seed; the flip measurement: 704 real cells — the per-family flip counts are small (1–7) and are reported as counts, never as rates per family |
| uncounted trials | none added: no trial is registered by this fold; the batch trial's basis gains text, its id and count are unchanged |
| cost differences | the flip measurement charges the same flat 10 bps on both vintages, so cost cancels; stated in its basis |
| a settled ruling it re-opens | none: addendum 132 (disposable cache) stands — no bars are retained; R-TB-4 / L04 stand — the sidecar gains fields, loses none; CL-140's two rulings stand — `decide` takes no new input; the row's "re-judge?" question is raised, not taken |
| an existing module it duplicates | checked: KC4's `data_hash` (file-level, name+size+bytes) is the pattern and is extended, not copied; `cache_provenance.py` verifies the record's SHAPE and symbol and never its content — the digest sits beside it; T0's revision check is signal-level over 30 bars after intake — a different question, left as is |

What broke and was fixed: the two reader defects above. What was dropped: nothing — no design failed
its adoption rule.

## Readings

- `scripts/restated_trials.py` on the live stores: `{"rows": 5485, "verdicts": {"UNRECORDED": 5485}}`.
- The vintage ledger is empty on this tree until the daemon's `ensure` restarts the creation loop on
  this code (an elevated restart on a code change — `project_elevated_ensure_restarts_daemons`); the
  first refresh writes the first row per series, and the first RESTATED reading needs two.

## Limits, stated

- `LIMIT — by design:` no bars are retained (addendum 132); a RESTATED row can be located to a year,
  never reproduced bar for bar. A reader that needs the old bars has the vintage's digest to refuse
  on, not the bars to re-score on.
- `LIMIT — measured:` a change confined to the first shared year is `ambiguous` between a correction
  and a back-adjustment at year granularity; flagged on the record.
- `LIMIT — measured:` a vendor change to the NUMBER OF DECIMALS re-writes every text digest without a
  value changing; the consumed-rows digest does not move for it, and the two are recorded side by
  side so the case is visible.
- `LIMIT — by design:` the ledger row's `change` is against the PREVIOUS publish of the same file; a
  judged row's verdict is located against the vintage its digest names, through the ledger, so the two
  agree only when no publish was missed; a ledger that loses a row reads `DIFFERS` for that vintage.
- `LIMIT — by ruling:` 5,485 judged rows predate the fold and read UNRECORDED for ever; re-deriving an
  identity for them would be inventing a record.
- `RULING` (raised, the row's own words): whether a RESTATED judged trial is re-judged, on the new
  vintage, at the loop's own doors — the flip measurement above is the first evidence (2.84% of
  cells flip the screen; `macd` carries a third of them).

## Dated addition, 2026-10-16, same session — CL-292, found by a peer running a gate, FIXED

**The finding (prod-49, running `scripts/mc_loop_stage_noop.py` on 9465cf1):** I5 HERMETIC went
RED — the drive, whose `get_bars` is a fake serving the gate's world, read 16 live paths
`data/cache/<flat|short|stale|trend><n>-usd_cc_daily.provenance.json`. Reproduced here: the first
build of `prepare_instrument`'s source block RE-DERIVED the cache path beside the live cache
(`market_data.cache_path`, which resolves against `md.CACHE`) and opened the sidecar there, whatever
`get_bars` had actually served. Two owners of "which file was read" — the data layer and a path the
loop derived — and they disagree exactly when the drive is hermetic (K05). On 3bfe6dc, before F29,
I5 HOLDS; the defect is this fold's own.

**The fix, inside this fold's own diff, no check changed:** `market_data._read_cached` and
`_publish` record the paths this process served from (`_TOUCHED`); `source_identity(symbol,
interval)` answers ONLY for a served file, opening nothing otherwise and saying so; `prepare_instrument`
asks that and derives no path. Plant (`test_plant_the_loop_asks_the_data_layer_and_opens_no_live_sidecar_itself`,
RED on 9465cf1: the old `cache_path` / `read_sidecar` calls) and twin
(`test_twin_source_identity_names_the_file_the_data_layer_served_from`: a published or read file is
named with its op; 4h follows the 1h file it is served from; an un-served interval reads no digest).
Re-run of the no-op gate on the fixed working tree: the "after" leg (the working tree) reads nothing
live; the "before" leg (`git show HEAD:`, still the unfixed 9465cf1 code) still reads the five paths it
reached before the run ended — the gate reads GREEN on I5 once this fix is at HEAD on both legs.
Logged through the door as **CL-292** (cluster F29, K05, FIXED in the same commit). What the fix does
that the finding does not require: the judged row's `data.source` can no longer name a file the series
did not come from, in the live loop either — a resample served from the 1h file names the 1h file.
