# R-CL702-1: the planted rows in the live `artifacts/paper_test/` folder: archive, mark or keep — the four steps

Session A10, worktree wt-A10, 2026-12-02. F177-PAPER-TEST-LOG-RESIDUE, row CL-702. Dispatched from batch B-2026-12-02. Ruling cell (vault `05-build/open-items.md`, row CL-702): *"YES — whether the planted rows already in the append-only paper log are archived, marked or kept as they are"*.

**Four-step: step 4 of 4**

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

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-12-02 by a research-leg agent; each quote below is from the official text fetched in that run (the fetch returns exact extracts, not the whole page; partial reads are said so). Every A source binds a public body or a broker-dealer, none binds this estate: they inform our own rule by analogy only. That scope limit is carried into step 3.

| Grade | Source | Depth | Quote, location | Bears on |
|---|---|---|---|---|
| A | 44 U.S.C. 3301 (statute) | full text | (a)(1)(A): a record is information *"made or received ... and preserved or appropriate for preservation ... as evidence of the organization, functions, policies, decisions, procedures, operations, or other activities ... or because of the informational value of data in them"* | 1.8 (a): a record needs BOTH business origin AND evidential or informational value; the 2026-08-05 ruling (*"Nothing there is evidence"*) speaks to the second |
| A | 36 CFR 1222.16 (regulation) | full text | (a) *"Agencies must develop recordkeeping requirements to distinguish records from nonrecord materials"*; (b)(1) *"If a clear determination cannot be made, the materials should be treated as records"*; (b)(2) nonrecords must be *"readily identified"* and *"segregable from records"*; (b)(3) *"Nonrecord materials should be purged when no longer needed for reference"*, *"NARA's approval is not required to destroy such materials"* | 1.8 (a) both ways: clear nonrecord may be purged without approval; an UNCLEAR one is treated as a record. Two of our owners disagree (route step 3), which is the unclear case until he rules |
| A | 36 CFR 1222.10(b) | full text | (b)(5) *"Preserved means the filing, storing, or any other method of systematically maintaining documentary materials"* | against the 08-05 side: an append-only folder is a systematic method of keeping |
| A | 36 CFR 1230.3(b) | short phrases | unauthorized destruction includes *"disposal of an unscheduled or permanent record"* | 1.8 (c): once a record, deleting without a schedule is the defect; silent on nonrecords |
| A | 36 CFR 1236.20(b) | full text | (b)(6) *"enable the migration of records and their associated metadata to new storage media or formats"*; (b)(7) *"Identify and delete temporary records that are eligible for disposal"* | 1.8 (b): migration to a new format is part of keeping; deletion of eligible temporary records is expected, authorised |
| B | NARA, FAQs for GRS 5.2 (June 2023; regulator guidance, sells nothing, non-binding) | full page | *"Transitory records are required for only a short time"*; *"Only reference copies are non-records"*; *"Just because something is a copy does not mean that it is non-record."* | the counter-view on 1.8 (a): short-lived output is a record on a SHORT schedule, disposed of through the schedule, not outside it |
| A | NSW GA48, "Source records that have been migrated" (statutory authority under State Records Act 1998 s21(2)(c); reissued 2025-12-11) | full page | s3: *"The migration is planned, documented and managed."*; *"Pre and post migration testing proves that authentic, complete, accessible and useable records can and have been migrated."*; *"Source records are kept for an appropriate length of time after the migration."*; destruction *"must be appropriately approved and documented."* | 1.8 (b) and A1 directly: a source may go after migration only if tested before and after, held for a period, and its destruction approved and documented. Sets no hold length (*"organisational risk assessment"*) |
| A | 17 CFR 240.17a-4(f)(2) | full text | (i)(A) an audit trail that *"will permit re-creation of the original record if it is modified or deleted"*; (i)(B) *"Preserve the records exclusively in a non-rewriteable, non-erasable format"* | 1.8 (b): WORM is one of two compliant forms; the other admits deletion where the original is RE-CREATABLE. A byte-exact, digest-checked reconstruction is that in kind |
| A | SEC Rel. 34-96034, 87 FR 66412 (2022-11-03) | partial (first 200,000 of 341,909 characters) | the audit trail must capture *"all modifications to and deletions of a record or any part thereof"* (66418); *"One of the goals of this rulemaking is to make Rules 17a-4 and 18a-6 more technology neutral."* (66428) | 1.8 (b), (c): a deletion is allowed only if the deletion itself is recorded and the original stays re-creatable |
| C | Wheatley, "Migration: a CAMiLEON discussion paper", Ariadne 29 (2001; unreviewed, sells nothing) | full text | *"The only kind of migration which does not pose a significant risk of loss is a reversible migration"*; *"the litmus test of a backwards migration which recreates the original object precisely"* | shapes only (C): reversible migration proven by exact re-creation; never leaned on |

NOT USED (could not be read in full text in this run): ISO 15489-1:2016 (paywalled); CCSDS 650.0 OAIS / ISO 14721 (PDF unreadable here; its fixity and reversible-transformation wording is therefore unsourced in this note); 36 CFR 1222.14 (summary only); Schneier & Kelsey 1999 and Crosby & Wallach 2009 (abstract or unparsed; earlier store quotes in `research/R-CL404-receipt-chain-store.md` and `R-CL405-receipt-chain-watch.md` were not re-read, so they are not carried, by the four-step rule).

### 2.1 What the sources change against step 1

1. **K0's break (i) is the decisive one, and the sources say who resolves it.** 1222.16 (a) puts the record/nonrecord line on the organisation's own written requirements, and (b)(1) says an unclear case is a record. Our two owners disagree, so until Hussain rules, the folder is to be treated as a record (S6 governs), and any purge before his ruling is the defect 1230.3 names. A ruling that the folder is test output (confirming 2026-08-05, and carving the gitignored test sink out of S6 by dated note) makes it clear nonrecord, which 1222.16 (b)(3) lets be purged without further approval.
2. **A1 is legitimate preservation only in its staged form.** GA48 and 17a-4(f)(2)(i)(A) agree that a migrated source may go if the migration is tested before and after, the original is re-creatable, it is held a while, and the removal is approved and recorded. Step 1's A1 removed the original in the same act; that form is not supported. A staged A1 is: write the archive as a NEW file (no live byte touched), prove the reconstruction byte-exact against the four digests, hold the original, and remove it only on his recorded word.
3. **K1 stands but cannot settle the question.** Marking (the CL-686 pattern) satisfies 1222.16 (b)(2)'s *"readily identified ... segregable"* without settling (a); it leaves the contradiction in force.
4. **NARA's counter-view narrows A2 further**: even worthless transitory output goes through a schedule. Deletion without a recorded act stays dropped.

## 3. Step 3: refined options and the recommendation

### 3.1 The option step 2 added, A1s (staged archive), broken alone on the stores

A1s: write a lossless archive as a NEW file, prove the reconstruction byte-exact against the source digests, keep the original for a hold period, and remove the original only on Hussain's recorded word, the removal itself recorded (GA48 s3; 17a-4(f)(2)(i)(A)). Measured 2026-12-02 on the live tree, read-only, by `research/measure_cl702_zstd_roundtrip.py` (results `research/measure_cl702_zstd_roundtrip.json`; the archive held in memory, nothing written).

- **Format: the bespoke run-length form of step 1 is replaced by STANDARD zstd.** Python 3.14's stdlib `compression.zstd`, level 19, streaming: the four files (4,409,192,313 bytes) compress to **640,203 bytes** (decisions 638,978; entries 411; exits 359; realized 455), in 19.2 s, and decompress in 5.1 s to sha256 **identical on all four** (eca41a8e…, f0842851…, 2c36f555…, c6f8e963…, the step-1 digests). The run-length form was 71 KB but needs our own decoder to restore; plain zstd is restored by any zstd tool. Break of step 1's form: a restore that depends on this estate's code is a restore that dies with it. Dropped in favour of zstd; 569 KB is the price.
- **Location.** `artifacts/cl702_paper_test_archive/` is not gitignored (`git check-ignore` returns nothing), so the archive is COMMITTED: it reaches the remote with the trunk and is append-only under S6 itself, which is the right home for evidence. Placed under `data/`, it would reach only the nightly D: copy. A 640 KB binary in git is acceptable; nothing larger is proposed.
- **Interpreter.** `compression.zstd` exists from Python 3.14, the estate's pinned interpreter (`adaptive_apex/governance/environment.py`); a restore without it uses the zstd command-line tool on the same frames. Holds.
- **The one door after removal.** `trade_recorder.read_decisions` returns an empty read for an absent file (*"if not os.path.exists(path): return out"*) and `count_decisions` then counts 0, so removal passes the door; a partial or rewritten file would be refused (*"shorter than its declared unkeyable prefix ... Refused"*), which is correct. The declaration `UNKEYABLE_DECLARED["artifacts/paper_test/decisions.jsonl"]` would then describe bytes that live only in the archive: it must name the archive in the same act. `tests/test_cl785_decision_key.py` pins the declaration's figures (lines 165-166), not the live file, so it does not move.
- **Re-pollution.** The release the standing loops run is `r20261118-9af1181` (`releases/current/RELEASE.json`, commit 9af1181e, 2026-11-18), which carries CL-386's fix 6a45c7a3 (`git merge-base --is-ancestor`). The release before it (`r20261111-b88fad4`) did not, which fits the unexplained write of 2026-11-13 16:31 (route step 5) without proving it. Nothing current writes the folder.
- **No live byte touched before the word.** Writing the archive READS the live files (no writer since 2026-11-13) and writes only the new archive. The removal is the only act on an existing live byte, and it is the act that waits.
- **Duplication (addendum 411 item 7).** `adaptive_apex/governance/shared_watch.py` copies small shared files gzip-compressed, whole in memory, as a watcher; it is not an archiver for a 4.4 GB store and is not duplicated. No module archives a store (`capability_inventory --check` compress, zstd, run-length, migrate). Holds.

A1s survives every break measured. Its hold period is a new figure but not in a decision path; it is set in 3.3 with its basis.

### 3.2 The refined options

Every surviving option shares one act that touches no live byte and is useful under every ruling: **the archive** (A1s's first half). Without it the folder's only evidence (the 48 torn lines, the run structure of CL-386's leak) has no copy off the disk (1.1, backup); with it, 640,203 bytes carry all 4,409,192,313 byte-exact to the remote.

- **R-K (keep, marked, archived).** Hussain rules the folder a record (S6 governs it). The original stays as it is; the archive is a committed copy; the folder is marked by a committed manifest (all four files: bytes, rows, sha256, provenance), and `UNKEYABLE_DECLARED` cites it. No live byte touched, ever.
- **R-A (archive, hold, then remove on his word).** Hussain rules the folder test output and not a record, confirming 2026-08-05 by name and carving `artifacts/paper_test/` (only) out of S6 by dated note. The archive is committed and its restore proven from a fresh clone of the remote; the original is held at least 7 days after that proof; then removed by his recorded act, the removal and the digests written in an addendum, and `UNKEYABLE_DECLARED` amended in the same commit to name the archive. 4.4 GB freed.
- K0 (no act) is dominated by both: it keeps the contradiction and leaves the evidence with no off-disk copy, for no saving.

Hold period, R1: **7 days after a byte-exact restore from a fresh clone of the remote, CHOSEN A PRIORI.** The risk a hold covers is a bad archive (GA48: *"Source records are kept for an appropriate length of time after the migration"*, length left to *"organisational risk assessment"*); a restore proven from the remote removes that risk directly, so the hold only gives a reader time to object. 7 days spans one full weekly cycle of the estate's reviews. It is not in a decision path.

### 3.3 Break-test before adopting (addendum 411's seven items)

| Item | R-K | R-A |
|---|---|---|
| reused holdout | none: no statistical selection is made | none |
| hindsight labels | "planted" is read from each writer's code and `git log -S paper_test` (1.1), not from the rows' content after the fact | same |
| small N per cell | four files, each judged by an exact digest, not a sample | same |
| uncounted trials | two archive forms tried, both reported (run-length 71 KB, needs our decoder; zstd 640 KB, standard); zstd kept on restorability, not size | same |
| cost differences | +640 KB in git, 25 s CPU once; frees nothing | +640 KB in git; frees 4,409,192,313 bytes (0.24% of free disk); one removal act |
| a settled ruling it re-opens | none: S6 and 2026-08-05 both stand, unreconciled | **re-reads S6 for one folder**: a change to a standing rule, his alone; it CONFIRMS 2026-08-05 rather than re-opening it. CL-686's *"not to be done: deleting rows"* was scoped to the vintage ledgers; R-A removes no content (every byte re-creatable), but the removal is flagged to him beside that precedent |
| an existing module it duplicates | the manifest must not become a second owner of the decisions file's rows and bytes: `UNKEYABLE_DECLARED` stays the reader's owner and cites the manifest. `backup.copy_estate`'s sha256 manifest is the pattern followed, not a module duplicated (it copies to D:, not to git) | same |

Nothing breaks that cannot be made honest. The one item that R-A cannot settle by engineering, a standing rule read for one folder, is exactly the ruling.

### 3.4 The recommendation

**R-A**, with the archive and its proof built now and PROVISIONAL, and the removal waiting for his word. Reason, from steps 1 and 2: the folder's founding ruling says it holds no evidence; the only evidence it does hold is preserved byte-exact by the archive (17a-4's re-creation test, GA48's tested migration); disposal of clear non-record material needs no further authority once the organisation has drawn the line (36 CFR 1222.16(b)(3)), and the line is his to draw because our two owners disagree (1222.16(b)(1)). If he rules the folder a record, **R-K** follows with nothing built in vain: the archive is its off-disk copy.

Built PROVISIONAL now (engineering, no live byte touched): a store archiver and verifier (zstd frames, a manifest of bytes, rows and sha256 for source and frame, refusing to overwrite an existing archive and refusing a source that changes while it is read), its tests and gate, and the committed archive of the four files with the manifest. Waits for his word: the S6 dated note, and the removal of the original.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl702_store_archive.py` exists)

*Dated note, 2026-12-02, after the results (session A10): this pre-registration's gate is `scripts/mc_cl702_store_archive.py`, named in the heading above as committed at 9032827f; it is restated in the body because `tools/ask_readiness.py` G1 reads the body only. Nothing pre-registered below is changed.*

### 4.1 The mechanism under test (M)

`archive(files)`: for each file, one zstd frame (stdlib `compression.zstd`, level 19, streamed in 1 MiB chunks), and one manifest naming every file with `bytes`, `lines` (count of b"\n"), `sha256_src`, `sha256_frame`, `level`. The source's (size, mtime_ns) is read before and after; any change REFUSES the archive. Writing into a destination that already holds an archive REFUSES (append-only, S6). `verify(manifest, frames, source=None)`: each frame decompressed by streaming; its byte count and sha256 must equal the manifest's, and the frame's own sha256 must equal `sha256_frame`; the manifest's file set must equal the frame set. With `source` given (the pre-removal proof), each restored file's sha256 must also equal the SOURCE file's freshly read sha256, and the source's file set must equal the manifest's. **Only the source-comparing form can catch an archiver that alters bytes before it hashes them** (plants P1-P3), which is why R-A's removal requires it.

### 4.2 Healthy worlds (each must be GREEN)

200 synthetic stores per seed. Each store: 1 to 6 files; each file 0 to 50,000 lines drawn with repetition (runs of 1 to 5,000) from a vocabulary of 1 to 200 distinct lines of 1 to 5,000 bytes; per line terminator LF or CRLF; torn lines (two lines cut and joined) at rate 0 to 1%; the final line unterminated in 30% of files; 5% of files empty; 10% of vocabulary lines random bytes including invalid UTF-8 and NUL. GREEN: `archive` succeeds and `verify(..., source=...)` passes on every file, with the restored sha256 equal to the source's.

### 4.3 Plants (each must be caught in every trial)

At least 50 trials each, drawn on the healthy worlds. Caught = `archive` REFUSES or `verify(..., source=...)` FAILS.

- P1 the archiver normalises CRLF to LF before hashing and compressing (trials drawn only on files holding a CRLF).
- P2 the archiver drops a final unterminated line (files with one).
- P3 the archiver drops blank lines (files with one; a blank line is planted where absent).
- P4 a frame truncated by k bytes, k uniform in 1 to len-1.
- P5 one byte of a frame flipped.
- P6 the source appended to between the archiver's first and last stat.
- P7 one file omitted from the archive.
- P8 an archive written into a destination that already holds one.

### 4.4 Replay on the live store (read-only)

`archive` and `verify(..., source=...)` on the live `artifacts/paper_test/` four files, frames held in memory, nothing written. GREEN: all four verify, restored sha256 equal to step 1's digests (eca41a8e4b1b8435…, f0842851fd220f3f…, 2c36f5552dbc482a…, c6f8e963bceb79fa…).

### 4.5 The decision rule (fixed now)

Seeds: fixed `[702]`, fresh `[20261202]`. **ADOPT M** (the archiver R-A and R-K both rely on) iff, on both seeds, 200 of 200 healthy worlds are GREEN, each of P1-P8 is caught in 100% of its trials, and the live replay is GREEN on all four files. Any miss: M is NOT adopted, the archive is not committed, the recommendation falls back to R-K's marking alone (no archive), and the miss is reported as the finding. No figure here may be changed after the gate exists (R3).

## 5. Step 4 results, against the pre-registration at 9032827f (gate committed alone at c4b2137c, run 1; R24 declaration corrected alone at f0a9411c, run 2)

Run twice, 2026-12-02, `py -3.14 scripts/mc_cl702_store_archive.py --seed 20261202`, exit 0 both. **Run 1** on the gate at c4b2137c, output `research/R-CL702-1-gate/run_c4b2137c.json`. The commit route then refused the note because the gate's R24 literal named its fixed seed by a variable and declared no red, green or same-path keys (`tools/r24_conformance.py`); the literal alone was corrected and committed alone at f0a9411c (archive, verify, worlds, plants, seeds and rule unchanged), and **run 2** ran on it, output `research/R-CL702-1-gate/run_f0a9411c.json`. The two runs are identical in every count below. Nothing in the pre-registration was changed. One smoke before run 1 (seed 5, three worlds, `run_seed` only) is not a result.

| (runs 1 and 2, identical) | seed 702 (fixed) | seed 20261202 (fresh) |
|---|---|---|
| healthy worlds GREEN | 200 / 200 | 200 / 200 |
| P1 CRLF normalised | 199 / 199 caught | 195 / 195 |
| P2 unterminated last line dropped | 129 / 129 | 131 / 131 |
| P3 blank lines dropped | 200 / 200 | 200 / 200 |
| P4 frame truncated | 200 / 200 | 200 / 200 |
| P5 frame byte flipped | 200 / 200 | 200 / 200 |
| P6 source appended mid-read | 200 / 200 | 200 / 200 |
| P7 file omitted | 200 / 200 | 200 / 200 |
| P8 archive over an existing one | 200 / 200 | 200 / 200 |

Every plant clears the pre-registered floor of 50 trials (fewest: P2, 129). Live replay: GREEN on all four files, restored sha256 equal to step 1's digests, frames 638,978 + 411 + 359 + 455 = **640,203 bytes**, the same as the step-3 measurement.

**By the decision rule of section 4.5: M is ADOPTED.** R-A stands as recommended in 3.4; R-K remains the fallback if Hussain rules the folder a record.

**Simulation leg:** scripts/mc_cl702_store_archive.py (R24 at f0a9411c: plants P1-P8 RED in every trial, twin 400 healthy worlds GREEN, fixed seed 702 and fresh 20261202, live replay read-only; runs 1 and 2 identical).

**Agreement:** the three legs agree on the archive and disagree on nothing measured. The code (the stores, read on the live tree) shows 4.4 GB of 123 distinct planted lines that nothing reads and nothing backs up, which a standard zstd frame carries byte-exact in 640,203 bytes; the research (17a-4(f)(2)(i)(A) re-creation, GA48's tested migration, 36 CFR 1236.20(b)(6)) says such a migration preserves the content, and that disposal of the source needs a clear classification and a recorded, approved act; the vault and ledger (the 2026-08-05 ruling against S6) disagree with EACH OTHER on whether the folder is a record, and no measurement can settle that. That disagreement is the ruling R-CL702-1 asks for; the simulation settles only that the archive is safe to rely on whichever way he rules.

### 5.1 What goes to Hussain (R-CL702-1)

Is `artifacts/paper_test/` a record? (1) **No: test output, as ruled 2026-08-05** (recommended): a dated note carves that folder alone out of S6; the archive is committed and its restore proven from the remote; after 7 days (chosen a priori) the original is removed on his recorded word, freeing 4.4 GB. (2) **Yes: a record under S6**: the original stays untouched forever, marked by the committed manifest, with the archive as its first off-disk copy. Built now under either answer, PROVISIONAL: the archiver and verifier, their tests, and the committed archive with its manifest. No live byte is touched before his word.

## 6. After the ruling (dated 2026-12-02, session A10)

*Dated note, 2026-12-02 ~22:25Z:* R-CL702-1 is RULED by Hussain, *"yes for item 8"*: option (1), ledger addendum 1539 (5b5e716b). This section records what was done under it and what waits. Nothing in sections 1-5 is changed.

### 6.1 The remote restore proof, built

`tools/store_archive.py remote-verify URL REF COMMIT REL --source SRC_DIR` reuses the nightly's own drill (`backup.remote_drill`, CL-749: a bare single-branch clone from the declared URL, COMMIT present and reachable from the cloned head, `git fsck` over every object), reads the archive at REL out of COMMIT as raw blobs (`git cat-file blob`: no checkout, no line-ending filter between the remote's bytes and the check), and holds every restored file to the manifest AND to the source re-read (`store_archive.verify(source=...)`, the form plants P1-P3 require). New module function: `store_archive.from_blobs`. Tests `tests/test_cl702_store_archive.py`: a twin (a pushed archive restores byte-exact from a fresh clone of a bare remote) and two plants (altered archive bytes on the remote; a commit the remote never received), all three RED on HEAD 5b5e716b, where the verb does not exist (HEAD's tool exits 2, "invalid choice: 'remote-verify'").

### 6.2 Rehearsal on the real archive, NOT the remote proof

Run 2026-12-02 from a fresh clone of the LOCAL trunk (`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, ref `refs/heads/m14/kc4-spa-and-library-backtesting`, head 88437fee), commit 6c153f5f6189d6558968c4193a1a291fc140f4e3, against the live `artifacts/paper_test/`: **holds**, 4 files, 4,409,192,313 source bytes from 640,203 frame bytes, clone 128.8 s; sha256 of source: decisions eca41a8e…, entries f0842851…, exits 2c36f555…, realized_trades c6f8e963…. This proves the path and the committed bytes; it is not the ruled proof, which must clone the REMOTE.

### 6.3 The remote does not carry the archive yet

`git ls-remote origin` (git@gitlab.com:…/amos.git), 2026-12-02: `refs/heads/m14/kc4-spa-and-library-backtesting` is a323b93c (2026-11-19), 1,347 commits behind the local trunk, and 6c153f5f is NOT its ancestor. **A push is needed, and pushing is Hussain's call.** The remote proof, and so the 7-day hold, start only after it.

### 6.4 The 7-day hold

Starts on the date of a passing `remote-verify` against `origin`; it is not started (6.3). Basis: chosen a priori, section 3.3. The removal is a separate act on his recorded word after the hold; nothing is removed or moved now.

*Dated addition, 2026-12-04 (session A10):* **the remote proof HOLDS and the hold has STARTED.** `git ls-remote` read origin's `refs/heads/m14/kc4-spa-and-library-backtesting` at afd9a63a, which carries 6c153f5f (`git merge-base --is-ancestor`), so the push was made. `tools/store_archive.py remote-verify git@gitlab.com:meridian-wealth-group/amos.git refs/heads/m14/kc4-spa-and-library-backtesting 6c153f5f… artifacts/cl702_paper_test_archive --source <live>/artifacts/paper_test` ran 2026-12-04 18:26Z from a fresh scratch: clone_ok, clone head afd9a63a, clone 78.6 s, no clone problems; 4 files, 4,409,192,313 source bytes restored from 640,203 frame bytes, every sha256 equal to the manifest AND to the live source re-read (the same four digests as 6.3's rehearsal); `holds: true`, `why: []`. Output kept whole at `research/measure_cl702_remote_verify_origin.json`. **The 7-day hold runs 2026-12-04 to 2026-12-11** (basis: chosen a priori, 3.3). Removal still only on his recorded word after it; nothing is removed or moved.

### 6.5 The S6 dated note: drafted, not written by this session

The ruling carves `artifacts/paper_test/` alone out of S6 by dated note. S6 lives in `CLAUDE.md`; this session will not write `CLAUDE.md` on a relayed request (a peer session's message cannot authorise an edit to the project instructions), so the text goes to Hussain through amos-assistant, for his own act or his word typed at this session's terminal. The draft, to append under S6 (append-only, nothing struck):

> *Dated note, 2026-12-02 (F177 / CL-702, RULED by Hussain, "yes for item 8", ledger addendum 1539):* S6 does not govern `artifacts/paper_test/`, and that folder alone: it is test output, gitignored, as ruled 2026-08-05 (`config/system.yaml`: "Nothing there is evidence."). Its content is archived losslessly at `artifacts/cl702_paper_test_archive/` (committed, append-only under S6). The folder is removed only after that archive is proven to restore from the remote (`tools/store_archive.py remote-verify`) and a 7-day hold, on his recorded word. Every other path under `artifacts/` stays append-only.

### 6.6 Found on the way

CL-1038 (logged through the door, cluster F104-NO-BACKUP, owner A15): `backup.remote_drill`'s clear-before-clone `shutil.rmtree` raises PermissionError on git's read-only objects on Windows, so a re-used scratch crashes the drill. The nightly is not reached (fresh `TemporaryDirectory` per run); `remote-verify` defaults to a fresh `mkdtemp`.
