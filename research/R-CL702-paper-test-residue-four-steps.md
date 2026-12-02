# R-CL702-1: the planted rows in the live `artifacts/paper_test/` folder: archive, mark or keep — the four steps

Session A10, worktree wt-A10, 2026-12-02. F177-PAPER-TEST-LOG-RESIDUE, row CL-702. Dispatched from batch B-2026-12-02. Ruling cell (vault `05-build/open-items.md`, row CL-702): *"YES — whether the planted rows already in the append-only paper log are archived, marked or kept as they are"*.

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The claim, with its file and quote. CL-702: *"The live paper log `artifacts/paper_test/` holds about 4.4 GB of planted M11 scenario trades that the suite and the harness's gate and emitter runs appended until CL-386's fix; the file is append-only, so they stay, and nothing marks them as planted."*

- Step 1 (our cached data). Measured 2026-12-02 on the live tree, read-only, by `research/measure_cl702_paper_test.py` (census; run-length leg in `research/measure_cl702_runs.json`). Section 1.1 carries the figures. The store holds 1,529,463 decision rows that are **123 distinct lines**, and three trade files of 1,900 rows that are **one distinct line each**.
- Step 2 (the failing thing's own docstring). `adaptive_apex/scenarios/apex_harness_m11.py` `_h2_drive` (its comment at line 1889): the rows were *"recorded into the working directory's `artifacts/paper_test/`"*. The writer is fixed (CL-386, 6a45c7a3); the residue is not code.
- Step 3 (provenance and its scope). **Here the route answers, and it answers with a contradiction (R4 clause (a)).** The folder was made by Hussain's ruling of 2026-08-05 (commit 04768810, open item #45: *"Separate the jobs rather than picking a winner"*), and `config/system.yaml` lines 227-231 carry its scope: *"artifacts/paper/ production paper-bot output AND preserved evidence. Tracked, append-only"* and *"artifacts/paper_test/ test output. Gitignored. Nothing there is evidence."* CLAUDE.md S6 says *"`artifacts/` ... [is] append-only"*, with no exception for a gitignored test sink. CL-386 and CL-702 both call the folder *"the live append-only paper log"*. Two owners disagree on whether this folder is a record at all: the 2026-08-05 ruling says it is a test sink and holds no evidence; S6 read literally says it is append-only. That disagreement IS the finding, and it is why the row's question is Hussain's.
- Step 4 (who consumes it). Nothing reads the folder's rows. `grep paper_test` over `adaptive_apex/`, `scripts/`, `tools/` finds only the writer's comment, `tools/fold_clusters.py` (the cluster text) and `adaptive_apex/runtime/trade_recorder.py` `UNKEYABLE_DECLARED` (CL-785, 3a4799cf, today), which declares the decisions file's whole prefix (1,529,463 rows, 4,405,447,413 bytes) as *"F177's planted residue"* and skips it by its byte boundary. `read_decisions` has no caller pointed at this folder.
- Step 5 (the store of what happened). Last write to `decisions.jsonl` 2026-11-13 16:31:25Z, one hour after CL-386's fix commit (15:31:25Z); the three trade files 2026-11-12 21:51:41Z. Nothing has written since: CL-785's figure of 2026-12-02 and this measurement agree to the byte. Which run wrote the last 2,278,354 bytes after the fix (4,405,447,413 against the row's 4,403,169,059) is **not traced**: R4 clause (b), it survives as an unexplained write, not one answered. It is consistent with a harness run from code that did not yet carry the fix, which is CL-386's own mechanism.
- Step 6 (the ledger). Addendum 1186 LEFTOVERS: *"the 4.4 GB of planted rows already in the live paper log, append-only, so archiving, marking or keeping them is Hussain's — RULING CL-702"*. No ruling on the board's record (dispatcher, 2026-12-02). The nearest precedent, CL-686 (note under addendum 1184), ruled option (1), *"a frozen, committed list of the bad rows ... read by the one door ... no live record touched"*, and recorded *"Not ruled and not to be done: deleting rows"*. Its scope is the vintage ledgers, not this folder; it is a pattern, not a ruling on CL-702.

## Classification

Drill step 6: an act on a file S6 names append-only (an append-only rewrite) is a HALT class, so the act is Hussain's whichever option is chosen, and the contradiction at route step 3 (is this folder a record?) is his to settle. No money, venue order, universe, compliance or decision-path number is involved. By the 2026-12-01 rule (a ruling never parks a build), step 3's recommendation is built PROVISIONAL where it is code; any act on the live bytes waits for his word.

## Gap (R3)

What is missing: a recorded disposition for a folder that by its founding ruling holds no evidence, but by S6's letter may not be touched; and, where it is kept, a declaration that names all four of its files as test output (CL-785 names one). What the system does today in its absence: keeps 4.4 GB that nothing reads, unbacked-up (below), and every estate copy for a close copies the three small files and names the large one as skipped.

## 1. Step 1: break each option alone, on our stores

### 1.1 What the stores say

Measured 2026-12-02 on `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, read-only.

| File | Bytes | Rows | Distinct lines | Runs (order kept) | Run-length form, zstd | sha256 (first 16) |
|---|---|---|---|---|---|---|
| decisions.jsonl | 4,405,447,413 | 1,529,463 | 123 | 1,129,008 | 70,047 | eca41a8e4b1b8435 |
| entries.jsonl | 1,235,000 | 1,900 | 1 | 1 | 357 | f0842851fd220f3f |
| exits.jsonl | 1,041,200 | 1,900 | 1 | 1 | 325 | 2c36f5552dbc482a |
| realized_trades.jsonl | 1,468,700 | 1,900 | 1 | 1 | 390 | c6f8e963bceb79fa |

- Content. Every decision row is BTC-USD on kraken, one key shape, no clock field. Models: `trend_breakout_v1` 1,015,922, none (SKIPPED at INGEST) 509,975, `stub_alpha` 1,900, `ema_regime_v3` 1,618. First reasons: `REALISTIC_EDGE_TO_COST_TOO_LOW` 1,017,540; `FIELD_MALFORMED` (the planted bad `ts`) 445,237; `STALENESS_DETECTED` 64,738; `PASS` 1,900. The three trade files are 1,900 copies of one `stub_alpha` trade, entry and exit `2026-06-10T00:00:00Z`, one `trade_id`. Every row is a scenario fixture or a test's planted trade; no production writer has ever pointed here (`git log -S paper_test`: 04768810, the harness and test commits, CL-386 and CL-785 only).
- 48 lines do not parse (17 distinct). Each begins mid-object (`": "taker", "schedule_id": ...`): torn writes, two appenders interleaving inside a line. That is evidence of CL-386's mechanism (parallel suite workers appending to one file), not of any reader's input.
- Who copies it. The nightly backup (`adaptive_apex/governance/backup.py`) copies `data/` and the repository's non-ignored working files (`ls-files -m -o --exclude-standard`), so this gitignored folder has **no copy off the disk**. Every close, promotion and gate copy (`tools/release.py` `_copy_artifacts`, `ARTIFACT_COPY_CAP = 64 MB`) copies the three small files (3.7 MB) and skips `decisions.jsonl` by size, naming it.
- Disk. 4.4 GB against 1.8 TB free (df, 2026-12-02): 0.24%. One release estate copy measures 2.1-2.5 GB (`adaptive_apex/health/disk_watch.py` docstring), so the residue is about two estate copies.

### 1.2 K0, keep as is

Breaks. (i) The folder is named by two owners in two ways (route step 3) and stays so: a reader of CL-386 or CL-702 meets *"live append-only paper log"*, a reader of `config/system.yaml` meets *"Nothing there is evidence"*. (ii) Three of its four files carry no declaration; only `decisions.jsonl` is named, by CL-785. (iii) The one bit of evidence it holds (the torn lines, the 1,900 identical trades as the record of CL-386) has no copy off the disk. Holds: nothing reads it, it costs 0.24% of free disk and nothing grows it.

### 1.3 K1, keep the bytes and mark them by a committed declaration (no live byte touched)

Extend the one door that already declares this store: `trade_recorder.UNKEYABLE_DECLARED` (CL-785) names `decisions.jsonl`'s prefix by rows and bytes. The mark would name all four files by bytes and sha256 and say they are test output under the 2026-08-05 ruling. Breaks. (i) An existing module it duplicates (addendum 411 item 7) unless it is that module's extension: a second list would be a second owner of the same fact. (ii) The trade files have no reader door at all (`TradeRecorder` writes them; nothing reads them), so a declaration of them is read by nobody and is a record only. (iii) It frees no disk. Holds: no live byte touched, the CL-686 pattern exactly.

### 1.4 K2, mark in the file (append a marker row)

Breaks, measured on the code: `trade_recorder.count_decisions` refuses while any row past the declared prefix lacks the key (CL-785, 3a4799cf: *"count_decisions REFUSES while any row past the declared prefix lacks the key"*), so a marker row without `symbol` and `ts_origin` makes the store unreadable by the one door, and a marker WITH a key is a planted decision. No reader parses markers. **Dropped**: it cannot be made honest.

### 1.5 A1, archive losslessly, then remove the original from the live tree

The run-length form keeps every line in its order: 4,409,192,313 bytes become about 71 KB (71,119 bytes, the four zstd forms summed) under zstd, and the reconstruction is checkable to the byte against the four sha256 digests above. Breaks. (i) It removes a file S6 names append-only: the HALT class, his act, and it settles route step 3's contradiction one way (the folder is not a record) by act rather than by ruling unless he rules it. (ii) `trade_recorder.read_decisions` refuses a store *"shorter than its declared unkeyable prefix ... the store was rewritten (S6)"*; an ABSENT file reads empty, so removal passes the door, but a partial rewrite would not, and the declaration would then describe a file that is gone (the declaration must change in the same act). (iii) Where the archive lives decides whether it is backed up: under `data/` it is copied nightly; under `artifacts/` it is gitignored only if placed in `paper_test/`. Holds: the evidence survives (better than K0: an off-disk copy becomes possible at 71 KB), and 4.4 GB is freed.

### 1.6 A2, delete outright

Breaks. (i) As A1 (i). (ii) Loses the only record of CL-386's harm (the torn lines and the run structure). (iii) Buys nothing over A1: A1's archive costs 71 KB. (iv) The nearest ruling, CL-686, recorded *"not to be done: deleting rows"*, a pattern a deletion would cut against. **Dominated by A1; dropped.**

### 1.7 A3, move the folder whole to another volume, uncompressed

Breaks. As A1 (i), and it keeps 4.4 GB somewhere for 123 distinct lines. **Dominated by A1; dropped.**

### 1.8 What survives, and what the sources must answer

K0, K1 and A1 survive; K2, A2 and A3 are dropped. Step 2 must answer, from primary sources: (a) whether records-management practice treats test or fixture output written into a production location as a record that falls under retention (the S6 side) or as non-record material that may be disposed of (the 2026-08-05 side); (b) whether a lossless, digest-verified transformation of a store counts as preserving it (A1) under append-only or WORM retention regimes; (c) the counter-view: that removing anything from an append-only area, however worthless, erodes the rule itself.
