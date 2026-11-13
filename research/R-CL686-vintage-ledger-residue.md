# R-CL686 — the residue CL-483 left in the live vintage ledgers: which append-only remedy

Cluster F169-VINTAGE-LEDGER-RESIDUE (CL-686), session A2, worktree wt-A2,
2026-11-13. Handed by amos-assistant: station 5, research and break-test the
append-only remedies so the ruling can be presented. **The remedy is
Hussain's: it touches append-only live stores (a HALT class). No store was
written. Nothing here is built.**

Context: R-CL483-1 (ratified, addendum 1180, 1a10eaf4) keys each ledger on
its own file's folder, so no new residue is written. CL-686 is what the old
shared-folder key already wrote. A3's census and options are in
`research/R-F96-suite-writes-repo-cache.md` sections 1, 4 and 6.

Figures below come from two scripts, both under `scripts/`, run on
2026-11-13 with code at 756100be:
- `measure_cl686_vintage_residue.py --run-on 2026-11-13`: read-only, live tree.
- `mc_cl686_vintage_residue.py --worlds 200`: temporary folders only, R24 GREEN.

## 1. Route (R4) and re-verify (station 1)

**The claim:** the CL-686 row says *"no reader distinguishes the old ones from
real vintages"*, and *"a reader anchoring on a root ledger can take a planted
test row or another file's row as the vintage of a day"*.

The route stopped at **step 2 and step 4** (the reader's own docstring, and
who consumes the value). `adaptive_apex/testing/holder_restatement.py`
`_admissible` already filters at read. It keeps a row only when the row
*"describes THIS file from THIS vendor, was observed on a known day no later
than the run day, and reaches the admission"*. It says why: *"the ledger is
known to carry planted rows and pre-sample blocks (CL-483)"*. So half the
row's claim is false as written: the main consumer does distinguish the
residue. Whether it distinguishes it COMPLETELY is a measurement, below.

**Measured on the live tree (read-only):** 3,549 ledgers, 274,340 rows.

| Class (classified by the residue's own signature) | Rows | Ledgers |
|---|---|---|
| store vendor (`eodhd-intraday-1m`, the fx-candle store) in a root ledger | 506 | not counted |
| store vendor and observed 2026-12-01 (planted fx-candle test rows) | 248 | 1 (CHFZAR_FOREX_daily) |
| presample block (the row's first bar is the presample sibling's) | 77 | not counted |
| orphan ledger (no cache file in the root) | 14,472 | 16 |
| **derived**: a TRUE row whose stored `change` was computed against a residue row | 155 | 85 |
| true | 259,037 | — |

Five findings change the row:

1. **No reading changes today.** `anchor_for` is called exactly as `scan`
   calls it, for every registered daily holder leg (49), on 2026-11-13,
   2026-12-02 and 2027-01-01. It gives the same anchor with and without the
   residue: 147 of 147. `market_data.vintage_record`, the restated-trials door,
   gives the same row with and without it for all 671 judged rows that name a
   digest. **The 2026-12-01 planted rows are not a time bomb for this
   reader:** when their date passes, the vendor test still refuses them.
2. **No production reader reads the stored `change` or `previous_digest`.**
   `scripts/restated_trials.py` recomputes the change from the digest's year
   blocks (`fingerprint.verdict_for_row`). `history_change` locates "one
   comparison, never a chain". Only the writer reads the chain:
   `_record_vintage` takes `rows[-1]` as the previous row.
3. **The writer's exposure is one ledger, once.** CHFZAR_FOREX_daily ends on
   a planted row, so its next real publish stores one wrong `change`.
   EURUSD_FOREX_daily already took its one, on 2026-11-13, when a real EODHD
   publish compared itself with an fx-candle row (A3 predicted both).
4. **A class the row does not name: 155 derived rows.** They are TRUE
   vintages and must stay readable. Only their stored `change` is wrong. A
   VOID of these rows would destroy true history, and freezing does not
   correct them. Any remedy must leave them readable.
5. **The orphan ledgers are not all plants.** CTAS_US_splits, BTC-USD_CC_1m,
   SPY_US_1m and EURUSD_FOREX_1m belong to real subfolder stores (`splits/`,
   `minutes/`) whose history the old key filed in the root folder. They sit
   beside planted ledgers (PLANT_US_daily, X_US_daily, ZZZ_daily). **Every
   row in all 16 carries `observed_at` None, so the data cannot tell a real
   history row from a plant.** By the hold-only rule (where two states cannot
   be told apart, hold, never cut), no remedy may void or hide these rows as
   plants. `anchor_for` already refuses an undated row, and no production code
   reads a subfolder store's ledger (A3, R-F96 section 6). Today they are
   inert.

**Restated:** the residue is real and lasting in the RECORD (831 foreign or
planted rows in root series ledgers, 155 true rows with a wrong stored change,
16 unattributable orphan ledgers). It changes no READING today, because the
one consumer that could be misled already filters it. The remedy protects the
record, the writer (one ledger) and any future reader that reads rows
without `_admissible`'s filter.

## 2. Research, graded (leg 2)

Sources cited as known, not re-read in this session. Each one's interest is
named where it has one.

| Grade | Source | What it says, and how it is used |
|---|---|---|
| A | Snodgrass, *Developing Time-Oriented Database Applications in SQL* (2000); Jensen et al., *The consensus glossary of temporal database concepts* (1998) | Transaction time is append-only. A correction is a NEW fact about an old one, and what was believed then stays answerable. Option (b) and the manifest variant (a′) are both this shape. Option (c) is not: the new file forgets what the old one said unless the reader still reads it. |
| A | Double-entry bookkeeping practice: an erroneous entry is corrected by a reversing entry, never erased | The VOID row in (b) is a reversing entry: the error and its correction are both on the record. |
| A, argues the other way | IASB, IAS 8 (*Accounting Policies, Changes in Accounting Estimates and Errors*): a material prior-period error is corrected by RETROSPECTIVE RESTATEMENT of the comparatives | What is PRESENTED may be restated. That argues for a corrected view (a filtered reader), not a corrected store, and it is exactly how the estate already treats a measurement CORRECTION (`CostSchedule.corrects`, addendum 677). It does not license rewriting the record. |
| B | Greg Young, *Versioning in an Event Sourced System* (2017; the author sells event-store consulting and training) | Prefers compensating events, but accepts "copy and replace" (a new stream) when compensating is impractical. Its own warning carries over: every reader and writer must move to the new stream at once. Measured below, that is (c)'s failure here, where old releases keep writing. |
| B | Martin Fowler, *Event Sourcing* (2005; ThoughtWorks consulting) | Reversal and retroactive events, the same shape as (b). |
| B, argues the other way | Kafka log-compaction documentation (Confluent; sells a Kafka platform) | Compaction rewrites a log, keeping the latest record per key. That is the shape of a cleanup this estate refuses for live stores (CLAUDE.md's append-only rule; CL-167). Recorded as the alternative declined, not as an option. |

**Decision on A:** correct by an appended fact, never by an edit. Keep the
original rows readable for "what did we record then". Present the corrected
view through the one door.

## 3. Reconciliation (code, vault, research)

- **Code** runs a consumer-side filter (`_admissible`), so readings are right
  today, while the door (`read_vintages`) and the writer (`_record_vintage`)
  read the residue raw.
- **Vault and ledger** rule the stores append-only (CLAUDE.md, CL-167) and
  have a precedent for an appended VOID: CL-215, for the park store.
- **Research** agrees with both: an appended correction, original kept.
- **Where they disagree, and why:** the filter lives in ONE consumer and not
  in the door. That is an unbuilt intent rather than a stale document: CL-483
  put the filter where the first reader needed it. A second reader written
  tomorrow would not inherit it.

## 4. The break test (station 5): four arms against a clean twin

`scripts/mc_cl686_vintage_residue.py`. 200 worlds on seeds 0–199 and 200 on
fresh seeds 1000–1199. Each world goes through the REAL `_publish`,
`_record_vintage` and `anchor_for`. Residue is injected the way the old key
wrote it (fx-candle rows, presample rows, planted future-dated rows). A clean
twin of the same publishes is the truth. Each world independently carries
three perturbations: the presample sibling re-cut after the remedy (`recut`),
a genuine vendor change in a true row (`vendor`), and an OLD-release writer
making half the publishes after the remedy, first included (`old`).

| Arm | Leak (residue still read) | Lost (true rows hidden) | Misread (stored change wrong after the cut) | Anchor differs | Append-only kept | Healthy-world false positives |
|---|---|---|---|---|---|---|
| none (control) | 753 / 855 | 0 / 0 | 167 / 176 | 44 / 45 | yes | — |
| (a) filter at read, classified from LIVE state on every read | **148 / 207** | 0 / 0 | 104 / 124 | **23 / 26** | yes (no write) | 0 |
| (a′) filter at read, keyed on a MANIFEST classified once and frozen | **0 / 0** | 0 / 0 | 77 / 86 (all old-writer) | 0 / 0 | yes (no store write) | 0 |
| (b) appended VOID row per classified row | **0 / 0** | 0 / 0 | 90 / 100 (all old-writer) | 0 / 0 | yes (appends to up to 85 live ledgers) | 0 |
| (c) freeze, new file, reader reads the new file only | 0 / 0 | **1,211 / 1,359** | 187 / 186 | **187 / 187** | yes | **1,211 / 1,359 lost** |
| (c_hist) freeze, reader reads frozen then new through the manifest | 0 / 0 | 0 / 0 | 77 / 86 (all old-writer) | 0 / 0 | yes | 0 |

Figures are seeds 0–199 / 1000–1199. Every misread under (a′), (b) and
(c_hist) comes from the OLD writer. Split by the `old` perturbation over 60
worlds: new-code writers only, (a′) 0 of 32 worlds misread and (b) 0 of 32.
With an old writer, (a′) 24 of 28 and (b) 28 of 28.

**What each arm's figures mean:**

- **(a), live-state filter: refuted.** It leaks residue back whenever the
  state it classifies from moves. A presample re-cut (CL-285 re-cuts on a
  seam) moves the sibling's first bar, and the old presample rows read as
  true again: 148 and 207 leaks, 23 and 26 wrong anchors. **A second
  live-state rule failed harder.** The first classifier tried, "the row's
  vendor differs from the file's current sidecar", classified EVERY earlier
  true row as residue in a world whose last publish before the cut was a
  genuine vendor change (seed 1003). The sidecar is current state, not the
  row's identity. A residue rule must key on the residue's own signature,
  which is what the harness and the live measurement now use.
- **(c), freeze and new file: refuted as stated.** The new file forgets all
  history (1,211 and 1,359 true rows lost, 187 of 200 anchors wrong, and the
  same in healthy worlds, since freezing costs history whether or not there
  was residue). Rescued as (c_hist), it reads the frozen file through the
  manifest, so it IS (a′) plus a new file. It adds a split-brain the harness
  does not model: an old release keeps appending to the frozen path, and the
  new reader sees those rows only if it also reads the frozen file to its
  end. Nothing (c_hist) does is not done by (a′) alone.
- **(b), VOID rows: passes, at a cost.** No leak, no loss, a misclassified
  true row restored by a later REINSTATE append (0 restore failures). The
  costs: it APPENDS to up to 85 live ledgers (101 carry residue, less the 16 held orphans), a live-store write and the HALT
  class itself. Each VOID line is a row that every older reader must survive.
  Today's code does: `_admissible` and `vintage_record` need `blocks` and
  `digest`, and `_record_vintage` reads a VOID last row as "no previous"
  (`FingerprintMisuse`, caught; checked directly). But that survival is a
  property of today's readers, not a guarantee for future ones. And old
  writers misread in every old-writer world (28 of 28): the VOID line becomes
  their previous row.
- **(a′), manifest filter: passes, and writes no store.** One classification
  at a cut, frozen as a committed manifest of (ledger, line, digest) entries,
  read by the ONE door (`read_vintages`). A misclassification is undone by an
  appended manifest entry. A re-cut or a vendor change after the cut cannot
  move it, because nothing is re-derived. It gives the same answers as (b) on
  every measure, with fewer old-writer misreads (24 of 28 against 28 of 28),
  and the live ledgers are never touched.

**Scenario coverage the research names, checked:**
- what was believed then stays answerable (all arms but (c));
- a correction is itself correctable ((a′) and (b));
- every reader and writer moves together (Young's warning). No arm can do
  that while old releases run: every arm misreads only through an old writer,
  so the remedy is complete only from the adoption of a release that carries
  its reader. That is the release model's ordinary cost, and it touches only
  the stored change, which nothing reads.

## 5. Break-test before adopting (addendum 411's seven)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials,
  cost differences:** not applicable. No strategy, threshold or cost moves.
- **Hindsight labels, in the sense that applies:** the manifest is classified
  once, on signatures known now. A residue class found later is a manifest
  AMENDMENT (an appended entry, dated), never a silent re-classification.
- **A settled ruling it re-opens:** none. R-CL483-1 (where new rows go) is
  untouched. The append-only rule is honoured by (a′) and (b) and not
  approached by any arm. The orphan ledgers are held, per the hold-only rule.
- **An existing module it duplicates:** `_admissible` already filters at the
  consumer. (a′) moves the residue part of that filter into the door, so
  `_admissible` keeps its own clauses (vendor, run day, span) and a second
  reader inherits the residue part. The manifest is a new data file, not a
  new mechanism: the estate already reads declared, dated config through one
  owner (`config/void_evidence.yaml`, `config/outlier_policy.yaml`).
- **Determinism:** the manifest is data, so no clock is read. The 2026-12-01
  rows are excluded by signature, never by a date compared with today.

## 6. The options for Hussain (the ruling CL-686 asks)

Plain terms: the old storage key filed other files' rows and test rows into
the history records of some live price series. Nothing reads them wrongly
today, because the one important reader screens them out. But the records
are not clean, one series will record one wrong comparison at its next
update, and any future reader could be misled.

1. **(a′), RECOMMENDED: a frozen list of the bad rows, read by the one door.**
   No live record is touched. A list is committed once naming each bad row
   (ledger, line, digest). Every reader and the writer skip them. A mistake
   in the list is fixed by adding to it. Measured: no leak, no loss, no wrong
   anchor in 400 worlds. Cost: one data file and a change to `read_vintages`,
   which is fully effective once a release carrying it is adopted.
2. **(b) an appended VOID row per bad row.** The same results, but it writes
   VOID lines into up to 85 live ledgers (a live-store write), and every future
   reader must know to skip them.
3. **(c) freeze each polluted ledger and start a new file.** Refuted as
   stated: it forgets all history (about 1,200 to 1,360 true rows lost per
   200 worlds). Made honest, it becomes (a′) plus a new file, and an old
   release keeps writing to the frozen one.
4. **Leave it.** No reading changes today (147 of 147 anchors, 671 of 671
   judged lookups). The cost is one wrong stored comparison in
   CHFZAR_FOREX_daily, and the next reader written without the filter.

**Not offered:** deleting rows; treating the 16 orphan ledgers as plants
(they cannot be told from real history, so they are held under every
option); voiding the 155 derived rows (they are true vintages).

## 7. Dated addition, 2026-11-13 — RULED and built

**R-CL686-1, RULED by Hussain 2026-11-13: "1"** (ledger 0266d802): a frozen,
committed list of the residue rows (ledger, row, digest), read by the one
door, `read_vintages`; no live record touched; a mistake is fixed by
appending to the list. Not to be done: deleting rows, treating the 16 undated
orphan ledgers as plants, voiding the 155 derived rows.

**Built:**
- `config/vintage_residue.jsonl` is the list. Each entry names a row by
  ledger file name, its position AS RECORDED, its digest and its observation
  stamp, so it can never strike another row, including a same-named ledger
  in a test's temporary cache.
- `tools/vintage_residue.py` writes the list: `classify` by the residue's own
  signature (store vendor `eodhd-intraday-1m`; a first bar that is the
  presample sibling's), never listing an orphan ledger or a derived row, and
  idempotent. `restore` appends a restore entry and refuses a row that is not
  listed.
- `market_data.read_vintages` leaves listed rows out, through
  `residue_listed`. `as_recorded=True` returns the ledger as written. The
  writer's previous-row comparison reads through the same door.

**Measured on the live tree, through the new door:** 831 rows listed in 85
ledgers (754 store vendor, 77 presample), the exact figures section 1
classified. A re-run lists nothing new. No root ledger now ends on residue:
CHFZAR_FOREX_daily shows 39 of its 288 recorded rows and ends on an EODHD
row. Holder anchors 147 of 147 and judged `vintage_record` 671 of 671 are
unchanged. The 16 orphan ledgers (14,472 rows) stay readable and unlisted.

**Plants** (`tests/test_cl686_vintage_residue.py`), 5 passed:
- the plant: a listed store row LAST is read by no reader, the next publish
  compares with the last true row, and the record keeps every row;
- the twin: an unlisted ledger reads exactly as recorded;
- a listing whose identity differs strikes nothing;
- a restore brings the row back, appended;
- an orphan ledger is never listed, and a re-run is idempotent.

With the door's filter switched off, the plant and the restore test are RED
and the three guards GREEN.

**Stated limits:**
- The list covers the residue that exists on 2026-11-13. A new residue class
  is a dated `classify` re-run or a hand-appended entry, never a silent
  re-classification.
- Old releases read the ledgers raw until a release carrying this door is
  adopted (section 4's old-writer arm).
