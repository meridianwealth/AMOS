# R-CL787 — the vendor SLO counting: what a request is on our stores, and what the nightly now writes

Session A11, worktree wt-A11, 2026-11-20. Cluster F14-VENDOR-FETCH-AND-TIME, row CL-787, carrying
register row G36 `HC-DQ-SLO-WIRE`. Ruled by Hussain in ledger addendum 570 (2026-10-05): *"the
counting now; the alarm itself only once the threshold is derived from those counts"*, then
*"okay ratified."* Nothing here re-opens that ruling and nothing here sets a threshold.

## 1. Route (R4)

**The claim.** FILE `adaptive_apex/data_vendors/vendor_slo.py`, QUOTE (its `aggregate`):
`def aggregate(records: Iterable, endpoint_of, window_days: int = 28)`. Nothing in production
calls it, so the counts G04's threshold is to be derived from do not exist.

Read in order:

1. **Our own data.** No file under the health data folder of the live tree is an SLO store
   (listed 2026-11-20; the newest files are the nightly's own).
2. **The failing thing's docstring.** `vendor_slo.py`: *"the rate-based rung arrives when there
   are counted buckets to derive it from."* It says the counts are owed and does not say who
   makes them.
3. **Provenance and scope.** Addendum 570 section 3: *"It persists nothing. There is no store
   for it to accrue into."*
4. **Who consumes.** G04 `HC-DQ-5b`: *"Now blocked on `G36 HC-DQ-SLO-WIRE`"*. One consumer, and
   it waits.
5. **The store that records what happened.** This step answered a different question than the
   row asked, and it is the finding of this note: no store records a REQUEST, but two stores
   record its two outcomes (section 5).
6. **The ledger.** Addendum 570 ratifies the build; no later addendum disposes of it. The
   register row reads OPEN.
7. External research: section 4.

The defect claim survives every step (clause (b): silence at steps 1 and 4 is the claim
surviving). Grep on 67595f28 for `vendor_slo`, `slo_line` and `sli_for` across the library,
scripts and tools: the module itself and `adaptive_apex/scenarios/decline_staleness.py` only.

**A second claim met on the way, routed and CLOSED, not logged.** 250 rows in the live vintage
ledgers are dated 2026-12-01 and are not on the residue list. FILE (live tree)
`data/cache/vintages/X_FOREX_daily.jsonl`, QUOTE of one row: `"fetched_on": "2026-12-01",
"observed_at": "2026-12-01T00:00:00+00:00", "vendor": "eodhd-intraday-1m"`. Step 6 answered it:
CL-686's row, re-verified 2026-11-13, already disposes of them: *"the 16 orphan ledgers include
real subfolder stores ... so they cannot be told from plants and are held"* and *"the 2026-12-01
planted rows stay refused by vendor after their date"*. 249 of the 250 are in one orphan ledger
(no cache file beside it, last written 2026-11-13 16:30Z) and one is the 249th planted row of
`CHFZAR_FOREX_daily`, of which the list names 248. Not a new fault. This build's reader skips an
orphan ledger for that reason; the one CHFZAR row is a stated limit (section 8).

## 2. Differential

- **(G1) No caller.** The function exists and nothing runs it. The row's own reading.
- **(G2) No record of a request.** Even called, `aggregate` needs one record per request, and
  the only records the estate has ever handed it are refusals. A count of refusals has no
  denominator: `Observation.rate` would be faults over failures, not faults over requests.
- **(G3) The wrong classifier.** `aggregate` hard-wires `response_taxonomy.classify`, and a
  later owner, `fetch_memory.bucket_for`, corrects it on the shapes that carry no status.
- **(G4) No source at all for most of the declared set.** Seven of the ten SLIs name endpoints
  no store records a fetch of.

What separates them is section 5's measurement. G1 is true and is not the whole gap: wiring the
call onto the creation loop's refusal rows, which is what the row's "Where" cell proposes, would
have produced a store in which every request is a failure (G2), with 4,329 dated EODHD refusals
filed as faults (G3), and seven SLIs printed as nothing (G4). All four are built.

## 3. Gap

**Missing:** (a) a caller of the aggregation in the nightly; (b) a definition of a request that
our stores can supply; (c) a dated store of the counts; (d) a way for the aggregation to read a
bucket that was already decided; (e) a statement, per SLI and day, of whether it was counted.

**What the system does today in its absence:** nothing accrues. G04 reads as waiting on a
fortnight of counts while no count is being made, exactly as addendum 570 found on 2026-10-05,
46 days ago.

**What the mechanism does that the row's check does not require** (R3): the three states
(COUNTED, ZERO_REQUESTS, UNCOUNTED); complete UTC days only, with every missed night caught up;
undeclared endpoints tallied by name instead of raising or being filed under a declared SLI; the
first failure day left out because failures before the store began are unknown; orphan ledgers
left out; the window line saying how many days it really counted.

## 4. Research, graded

Read 2026-11-20 by a research leg (sources opened and quoted through a page extractor that
returns short fragments; none was checked against the page bytes). No source here measured a
CLIENT of a third-party API: all are written from the service owner's side. Nothing is graded A.

| Grade | # | Source (and, for a B, what its publisher sells) | What it says | Bears on | Does the build cover it |
|---|---|---|---|---|---|
| B | 1 | Google, *Site Reliability Engineering* ch. 4 (sre.google/sre-book/service-level-objectives) (Google sells Google Cloud; O'Reilly sells the book) | availability as the *"fraction of well-formed requests that succeed, sometimes called yield"* | the denominator is requests, not failures | yes: requests are successes plus failures |
| B | 2 | Google, *The Site Reliability Workbook* ch. 2 (sre.google/workbook/implementing-slos) (same) | *"the number of good events divided by the total number of events"*; *"5XX responses count against SLO, while all other requests are considered successful."* | a correct no stays in the denominator and is not a fault | yes: a REFUSAL is a request and never a fault |
| B | 3 | Google CRE blog, "Availability part deux" (cloud.google.com/blog) (Google Cloud) | *"perhaps you should exclude all "out of quota" response codes from your SLA accounting"* | THROTTLE and QUOTA; points toward EXCLUDING them | kept apart, not decided: each day stores every bucket, so G04's derivation can exclude them; the printed line counts them as requests |
| B | 4 | SRE book ch. 4; Workbook ch. 2 | *"not measuring behavior at the client can miss a range of problems that affect users"*; server logs *"will miss requests that fail to reach the backend"* | vantage point | yes by position: we are the client. By analogy (ours), a fetch that wrote to neither store is missed: section 8 |
| B | 5 | Workbook ch. 5 (sre.google/workbook/alerting-on-slos) | *"if a system receives 10 requests per hour, then a single failed request results in an hourly error rate of 10%"*; *"Combine smaller services into a larger service for monitoring purposes."*; its downside: *"a complete failure of an individual service may not count as a significant event"* | the level, and the origin of G04's ten an hour, which is the book's ILLUSTRATION and not a measurement of ours | the level is the ruled one; the downside is a stated limit of the level, not of this build |
| B | 6 | Workbook ch. 2 | *"your current performance can be a good place to start if you don't have any other information"*; *"if you set your initial SLO based on actual measurements, by design, you met your SLO."* | deriving the threshold from counts (G04, not this row) | not this row's; carried to G04 in the addendum |
| B | 7 | **Contrary.** SRE book ch. 4 | *"Don't pick a target based on current performance"* | against the ruled route of deriving from history | not this row's; carried to G04 |
| C | 8 | **Contrary.** Hauer et al., "Meaningful Availability", NSDI 2020 (abstract only; the body could not be opened) peer-reviewed, one company, no replication found: below A | a metric that *"avoids the bias in commonly used availability metrics"* | against a plain success ratio | see 9 |
| C | 9 | **Contrary.** A. Colyer's summary of 8 (blog.acolyer.org), UNVERIFIED against the paper | *"Users make less requests when a system is perceived to be down, which also skews the metric"*; skewed toward high-volume users | an outage shrinks its own count | **NOT covered, and it applies to us exactly**: section 8, the first limit |
| C | 10 | OneUptime blog (a monitoring vendor by its domain) | *"`0 good / 0 total` is undefined; it is neither 100% availability nor 0% availability."* | a zero-request day | agrees with the ruled wording; never leaned on. `Observation.rate` already returns None |

Not found: a primary source saying zero requests is undefined; any minimum request count; any
source arguing against an SLO on a dependency one does not control. Not opened: Hidalgo,
*Implementing Service Level Objectives* (403); Mogul and Wilkes, "Nines are Not Enough" (located,
not read).

**Decided on:** nothing is graded A, so nothing external decides. The decision rests on the
ruling (addendum 570) and on section 5's measurement; rows 1 and 2 SHAPE the definition of a
request, and row 9 shaped a limit.

## 5. Measured on our stores

Measured on this tree, 2026-11-20, read only, by `research/measure_cl787_slo_sources.py` (it
calls the shipped readers and `count_day`, and never `record`) against the live tree.

**Where a request's two outcomes are recorded.**

| Outcome | Store | Row | Since |
|---|---|---|---|
| a fetch SUCCEEDED | the vintage ledger beside each cache file | one row per publish, `observed_at`, the publisher's vendor name (`market_data._record_vintage`) | dated rows from 2026-10-16; 39,945 older rows carry no `observed_at` |
| a fetch FAILED | fetch memory's store under the loop-state folder | one `fail` row with the bucket acted on | 2026-10-29 (its first row) |

A third store, the creation loop's progress record, carries the same failures as `refusal`
fields. Since 2026-10-30 it and fetch memory agree row for row, day by day (14 dated failure
cells, identical in both). Fetch memory is read because it also records the daily OHLCV ask,
which writes no progress row, and because it stores the bucket.

**The two classifiers disagree, and by how much.** On the 59,734 DATED refusal rows of the
progress record: 43,214 Binance rows read REFUSAL by both; 11,853 EODHD rows read FAULT by both;
306 read REFUSAL by both; 32 Binance rows read FAULT by both; and **4,329 EODHD rows read FAULT
by `classify` and REFUSAL by `bucket_for`** (the vendor's "nothing here" with no status). Clause
(a): the contradiction is the finding. The count reads the bucket the estate acted on.

**What the counting would write tonight** (as of 2026-11-20): 21 complete days owed, 2026-10-30
to 2026-11-19.

| SLI | Fetches, 21 days | Faults | Other buckets |
|---|---|---|---|
| binance/klines | 12,769 | 7 | none |
| eodhd/eod | 75,571 | 3 | none |
| eodhd/intraday | 79,595 | 6 | none |

167,935 fetches and 16 faults. No REFUSAL, THROTTLE or QUOTA row falls in the window: every
refusal fetch memory holds was parked on its first day, 2026-10-29, which is the day left out.
Seven SLIs are UNCOUNTED: binance/exchangeInfo, kraken/OHLC, kraken/AssetPairs,
kraken/TradeVolume, eodhd/fundamentals, ibkr/marketdata-snapshot, ibkr/whatif. No undeclared
endpoint appears in the window. The read takes 3.2 s over 3,662 ledgers (277 MB, 336,995 rows).

**Two figures on the record are now measured to be wrong, and neither is corrected here.**
G04's arithmetic stands on *"~10 requests/hour"*; the measured rate is 167,935 fetches in 504
hours, about 333 an hour. And G04's fortnight is already on the stores: 21 complete days exist
the moment the counting runs once. Both belong to G04's own derivation, which is a new number in
a decision path and is not this row's.

## 6. Classification

Not money, not a venue order, not the universe, not compliance, not an amendment, not an
append-only rewrite, not an external send. **No new number enters a decision path**: the build
writes counts and prints a line; it files no receipt, raises no alarm and reads no threshold.
`WINDOW_DAYS = 28` is `vendor_slo.aggregate`'s own default (G04's four weeks, addendum 406) and
only sets how many days the printed line sums. Engineering; built under the ratification in
addendum 570.

## 7. Pre-mortem

Assume this failed in a month. Why?

1. *The counts looked healthy because a source went quiet.* A day with no vintage row reads
   ZERO_REQUESTS, never zero faults; a missing fetch-memory store writes nothing and says why.
2. *The nightly skipped nights and left holes.* Every missed complete day is caught up.
3. *A day was written half full.* Only days strictly before the run's UTC day are written.
4. *A new vendor or endpoint appeared and was filed under an old SLI.* The mappings return the
   publisher's own name; anything outside the declared set is tallied as undeclared.
5. *Someone read the line as a 28-day figure when 9 days were counted.* The line and each
   observation carry the days counted.
6. *The threshold was derived from a count that mixed refusals into faults.* The bucket is the
   one fetch memory acted on; the default of `aggregate` is unchanged for its other caller.
7. *The count grew an alarm by accretion.* A test pins that the module imports no receipt and
   no alert, and that a stored row has exactly five keys.

Not defended: a cache file deleted before the night that would have counted its day takes its
ledger out of the count (the cache is disposable by design); the fault numerator is the creation
loop's alone (section 8).

## 8. Stated limits

- **An outage shrinks its own count** (section 4, row 9). Fetch memory DEFERS asks: after five
  consecutive faults a vendor's breaker opens, a throttled or spent vendor is paused, and a
  faulted key backs off. A deferred ask is not a fetch and writes to neither store, so a long
  outage shows as a handful of faults followed by FEWER requests, not as many faults. The
  deferrals are counted only in memory, per run (`FetchMemory.deferred`), and logged as a line.
  Measured: no breaker opening falls inside the 21 days. Any threshold derived from these counts
  has to read a falling request count as a signal, or persist the deferrals first. Carried to
  the addendum as a leftover for G04.
- **The unit is a fetch, not an HTTP request.** A paginated fetch is one; a retry inside
  `http_client` is unseen. The row says so in the module's docstring and the line says
  "fetch(es)".
- ~~**The numerator is narrower than the denominator.** Every publisher writes a vintage row; only
  the creation loop writes fetch memory. A failure in the paper engine's bar refresh, the fx
  candle builder or the aux feeds is not in the count, while their successes are. The fault
  count is a FLOOR. Not measured: how many such failures there are, because no store holds them.~~

  *Dated correction, 2026-11-20, same day, after the build commit 056cc7f1 (A11): the struck
  bullet was written from the creation loop's code alone and was wrong about two callers. Checked
  by reading each caller.* `adaptive_apex/testing/bar_refresh.py` records into the SAME store
  (`_fm.shared(root)`), so the paper engine's failures ARE counted. `scripts/build_fx_candles.py`
  keeps its own memory (`FB.memory(store)`, vendor `eodhd-1m`) and publishes outside the cache
  root, so the fx minute builder is counted on NEITHER side, consistently. What stays true: a
  fetch made straight through an adapter (the aux feeds' `EodhdAdapter.fetch_ohlcv`, the breadth
  rebuild) writes neither a vintage row nor a fetch-memory row and is not counted at all; and a
  caller that publishes through `market_data` without consulting fetch memory would add
  successes with no failures. None was found by reading (the standing loops' callers of
  `get_bars` are the creation loop and the bar refresh); none was measured, because no store
  would show one. The step skipped was R4 step 4: who else writes the store. The companion OHLCV
  file a Binance fetch also writes (the second vintage folder, 218 ledgers) is the same request's
  second file and is deliberately not read, or each such fetch would count twice.
- **One planted row** in `CHFZAR_FOREX_daily` (dated 2026-12-01, not on the residue list) will
  be counted as one eodhd/intraday fetch on 2026-12-01, against about 4,000 that day.
- **Seven SLIs are uncounted** and stay so until something records their fetches.

## 9. Reconciliation

- **Code** (what runs): `aggregate` existed, pure, with one scenario caller.
- **Vault** (what was ruled): G36, *"the nightly calls the aggregation on the REAL refusal
  records and persists a dated bucket count per (vendor, endpoint) window; the report prints it;
  a day with no requests is recorded as ZERO REQUESTS and never as zero faults; and NO threshold
  and NO alarm ship with it."*
- **Research** (what is known): section 4.

Where they disagree, and why. The vault says *"on the REAL refusal records"*; a count of
refusals alone has no requests in it, so *"a day with no requests"* could not be told from a day
with no failures. That is an unbuilt intent, not a stale document: the row was written when
refusals were the only records the estate kept, 14 days before fetch memory and 11 before the
vintage ledger carried a time. The build reads the refusal records the row names (fetch memory's
`fail` rows are those records, with their bucket) and adds the successes, which is what the
row's own done-when needs.

## 10. Simulation

No figure, threshold or policy moves, so no Monte Carlo is owed and none was run. The plants and
twins are deterministic worlds written by the shipped writers
(`tests/test_cl787_vendor_slo_counts.py`): on HEAD 67595f28 the file fails at collection
(`ImportError: cannot import name 'vendor_slo_counts'`), which is the gap; with the build, 16
collected, 16 passed. Scenario coverage against section 4 is in the table's last column.

## 11. Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none
  applies; nothing is fitted, selected or priced.
- **A settled ruling it re-opens:** none. Addendum 570 is built as ruled. CL-686's disposition of
  the residue rows is read, not re-asked.
- **An existing module it duplicates:** `tools/capability_inventory.py --check vendor_slo`
  returns `data_vendors/vendor_slo.py` alone. The new module calls it and re-implements none of
  it. `fetch_memory.summary` counts asks per RUN in memory and persists none; it is not a second
  copy of this store.
- **What broke and was fixed:** the first reader took every ledger, orphans included; the
  orphan skip and its test were added after the 2026-12-01 rows were traced.

**Agreement:** code, vault and research agree that the count is per (vendor, endpoint), never
per series, and that no threshold ships. They DISAGREE on what is counted: the vault names
refusal records only, the research defines the SLI over all requests (section 4, rows 1 and 2), and the code had no
request record at all; the build follows the research and the row's own done-when, and says in
section 9 why the row's wording is an unbuilt intent.
