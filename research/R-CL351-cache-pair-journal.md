# R-CL351 — the cache pair is never written in place, and no loop reads it plainly (CL-351, F98)

Session adaptive-apex-oneclick-prod-49, 2026-10-22. Handed by Hussain in session
("Take cluster F98-IN-PLACE-STORE-WRITES"). Gate:
`scripts/mc_cl351_cache_pair_journal.py`, record under the CL-351 gate folder in
`artifacts/`. Pin: `tests/test_cl351_cache_pair_journal.py`. Census:
`adaptive_apex/governance/cache_reader_census.py`.

## 1. The gap, named before the build (R3)

F98 (CL-336, addendum 832) published the series cache pair, a CSV and its
provenance sidecar, by staging both and renaming them over the live files. A
Windows reader that opens a file without FILE_SHARE_DELETE refuses that rename
while it holds the file. Past a 311 ms retry budget the publish fell back to the
OLD in-place write (R-F98-2), which is exactly what a restart's kill tears. And a
kill between the two renames left a new CSV beside the old sidecar, which nothing
read for. Today, in their absence:

- under a busy outside reader, the publish wrote in place exactly as before F98;
- a mixed pair was served as a valid series whose completeness record described another one.

**What the mechanism does that the check does not require.**
- The publish never writes in place under any reader. It is a redo journal whose commit record is the sidecar's staged file.
- A kill at any point is FINISHED by the next reader, not just detected.
- The reader checks the digest of the exact bytes it parsed, so a lost journal is caught too.
- Every deferral names the process that blocked it.
- The census keeps a new plain cache reader out of every standing loop.
- The loops' readers now share delete, so the publish lands at all (freshness), which the gate's J3 does not ask.

## 2. Sources, graded

The grade is the first column. **A**: normative specification or vendor documentation (said which), or peer-reviewed. **B**: practitioner, self-published (maintainers' commits and threads; none sells a product here).

| Grade | Source | What it says, as used here |
|---|---|---|
| A | Microsoft, CreateFileW, `dwShareMode` (vendor documentation, normative) | "If this flag is not specified, but the file or device has been opened for delete access, the function fails. **Note** Delete access allows both delete and rename operations." A plain-open reader blocks the publish's rename. |
| A | [MS-FSCC] 2.4 FileRenameInformationEx, FILE_RENAME_POSIX_SEMANTICS (protocol specification) | "Existing handles to the replaced file continue to be valid. Any subsequent opens of the target name will open the renamed file". A share-delete reader keeps reading the old bytes. "SHOULD", not MUST, so measured here (§3). |
| A | Prabhakaran et al., "IRON File Systems", SOSP 2005, §6.1 | "the recovery procedure can reliably detect the crash and not replay the transaction, because the checksum over the journal data will not match the checksum in the commit block". The sidecar's pending is the commit record. |
| A | Chidambaram et al., "Optimistic Crash Consistency", SOSP 2013 | "During recovery, transactions are discarded upon checksum mismatch." |
| A | Pillai et al., "All File Systems Are Not Created Equal", OSDI 2014 | Atomicity-across-system-calls vulnerabilities "are exposed independent of the file system (i.e, via process crashes)". A kill alone mixes the pair. |
| A | Alagappan et al., "Correlated Crash Vulnerabilities", OSDI 2016 (THE OTHER WAY on detection) | "ZooKeeper and etcd fail to start if CRC checksums mismatch". Detection without recovery is unavailability, so a mismatch here is a MISS that refetches. |
| A | SQLite, "Atomic Commit" and "How To Corrupt An SQLite Database File" (vendor documentation; THE OTHER WAY on roll-forward) | "If the hot journal files are moved, deleted, or renamed after a crash ... the database may go corrupt." So the journal is never the ONLY guard. |
| A | LevelDB `CURRENT` (the code is the specification) | One rename of a small pointer commits a generation. This is the single-pointer design, considered and not taken (§5). |
| B | CPython #90161, eryksun (core developer) | "Delete access is still required, so the opens must share delete access"; the recipe is CreateFileW and `msvcrt.open_osfhandle`, which is `durable_replace.open_shared`. |
| B | CPython #59449, open since 2012 (THE OTHER WAY) | Steve Dower: "the compatibility issues are probably too significant" to change `open`'s default. Memory-mapped readers block whatever their share mode. |
| B | golang/go#32088, declined 2019 (THE OTHER WAY) | "FILE_SHARE_DELETE is not same as Unix behavior"; TOCTOU. A share-delete reader can see the file replaced under it, measured here as E2 (§3). |
| B | Git ps/mingw-rename (2024); Rust PR #131072; Mercurial posixfile (2011) | All three ship share-delete readers with a POSIX rename, and all keep a retry for programs they do not control. |
| B | Jan Kara, ext4 journal_async_commit (2014) | "Since all checksums match on journal recovery, we replay the transaction thus possibly exposing stale user data." The digest must cover the bytes consumed, so the door hashes the text it parses. |

The full graded review with every quote, including C-grade anecdote that shaped nothing, is the research agent's file in the session scratchpad, summarised here.

## 3. Measured on our own stores (2026-10-22, HEAD dd25f05)

- **The live cache at rest:** 4,016 of 4,016 pairs whose sidecar carries a digest agree with their CSV (6.25 GB read with shared opens, 104 s). 975 predate F29 and cannot be checked. 0 orphan temps.
- **The cheap trigger:** 0 of 4,991 live pairs have a CSV newer than its sidecar (2,835 sidecar newer, 2,156 equal). The door therefore hashes only where a whole publish never leaves the pair, with no false triggers today.
- **How long a real reader holds the file:** one plain `csv.DictReader` read of the largest cache file (`BTC-USD_CC_15m.csv`, 8.6 MB) holds it 443 ms; the p90 file (1.9 MB) 132 ms; the median (0.28 MB) 17 ms. A single real read exceeds the 311 ms budget. The fallback is reached in normal running, not only under the stress arm.
- **The census at HEAD:** 24 plain cache reads in standing-loop code. After the fold, 0, plus 2 declared OWED to prod-2f's claimed file.
- **E2, the hazard the contrary sources predicted:** readers outside the lock that read the CSV and then the sidecar.
  - Share-delete readers: 52 mixed pairs in 12,683 reads.
  - Plain readers: 0 mixed in 18,458, because a held CSV defers the publish, with 325 read errors.
  - No migrated reader holds the CSV while opening the sidecar. The two joint consumers that read the pair at different moments read one file through the door or across a whole census loop, so share mode does not move their window. That gap is pre-existing and is logged as CL-359 (F103), not folded here.
- **The PermissionError at open under a rename:** plain readers see transient `PermissionError(13)` under HEAD's own rename route (64 in 10 s), so it is not introduced by the journal (25 in 10 s under it).

## 4. Simulation (`scripts/mc_cl351_cache_pair_journal.py`; real processes, the manager's kill)

Fixed seeds 20261022 and 7, fresh seed 4242. GREEN, 7 of 7 invariants, 3 plants run, each RED as required. Two runs gave the same verdicts.

| Arm | Result |
|---|---|
| JOURNAL, 9 kill points | raw OLD until the first apply, MISMATCH between the applies, NEW after. After recovery: OLD through `pre_stage2`, NEW from `post_stage2`, never mixed, torn or left pending (J1, J2). |
| CONTEND build (`defer`), 15 s, 3 plain readers outside the lock | 11 to 12 publishes, 0 written in place, 0 refused, door reads 0 torn and 0 behind the newest commit, final recovery CLEAN (J3). |
| CONTEND plant (`in_place`, R-F98-2) | 29 to 30 of 30 written in place. Outside readers hit 66 torn or unreadable reads with NO kill at all (J4). |
| SHARED (the same writer, readers through `open_shared`) | 177 to 185 publishes, 0 deferred, 0 errors (J5). |
| DOOR | a mixed pair whose journal was lost reads as a MISS; a whole pair with a newer CSV that agrees reads as data (J6). |
| CENSUS | live 0 findings and 0 stale; the pre-fold commit 24 (J7). |

**Mutation proof of the pin, in a throwaway worktree.** Each mutation turns red exactly the test meant to catch it:

| Mutation | Tests that went red |
|---|---|
| publish `in_place` again | the deferred-publish test and the recover-pending test |
| no digest check | both mixed-pair tests |
| any pending counts as committed | the commit-record test and the real-kill test |
| clean-up removes the commit record last | the clean-up-order test |
| one reader back to plain `open` | the census test |

**Agreement:** the three legs agree on the mechanism.
- A plain reader blocks the rename (A: CreateFileW; measured 443 ms against 311 ms; simulated 30 of 30 in place).
- A journal whose commit record is the last staged file is finished or discarded at every kill point (A: IRON, OptFS; simulated at nine points).
- Share-delete readers let the publish land (B: Git, Rust, Mercurial; simulated 0 deferred against 10 of 11).

They DISAGREE once, and the disagreement shaped the build. The B sources present share-delete readers as the fix. The A contrary sources (Go's TOCTOU objection, Alagappan) predicted a mixed read without a crash, and E2 measured it: 52 in 12,683 for readers that join the two files. Hence:
- the door checks the digest of the bytes it parses;
- a mismatch is a MISS that refetches, never a refusal;
- the joint consumers' pre-existing gap is logged (CL-359) rather than assumed away.

## 5. The design

- `durable_replace.write_texts(..., if_refused="defer")`, a redo journal (`pending_path`, `pending_state`, `recover_set`, `DEFERRED`). Stage each file whole under `<file>.pending`, in order, by the kill-safe writer. Apply in order. The LAST file's pending is the commit record. A refused apply stops and leaves the committed suffix. An earlier set is finished, then removed last file first.
- `market_data._publish` uses it for the cache pair. A deferral is recorded with the processes holding the file (`durable_replace.holders`, the Windows Restart Manager). `recover_pending` runs after every publish and finishes every deferred pair in the cache.
- `market_data._read_cached` (the door) recovers the pair, serves the committed pending where an apply is still refused, and checks the digest of the text it parses whenever the CSV is newer than its sidecar or a recovery ran. A mismatch raises `CachePairMismatch`, which every caller reads as a MISS. `read_sidecar` prefers the committed pending.
- The 24 plain cache reads in standing-loop code move to `durable_replace.open_shared`, `read_shared_text` or `read_shared_bytes`: the same text or bytes, pinned by test. Two in `scripts/t2_live_run.py`, under prod-2f's F102 claim, are applied there and declared OWED until they land.
- `cache_reader_census` keeps it so.
- **Not taken: the single-pointer design** (LevelDB `CURRENT`). It is atomic by construction, but every reader must resolve a generation name: the census found 24 plain readers plus the door, `resolve_sidecar` and people reading files by name. Old generations need collection under the same sharing rules. The journal reaches the same kill-safety with no reader changing what it opens.
- **Not taken: "fail the publish, keep the old pair".** The process that fetched would read its own stale cache on its next call within the same sweep. The deferred pair is served to it instead.

## 6. Self-resolved provisionals, break-tested

- **R-CL351-1 (PROVISIONAL, IN FORCE AWAITING PRESENTATION).** The cache pair is published with `defer`, never `in_place`. This narrows R-F98-2 (pending presentation) to the two kill-switch writers.
  - Alternative: keep R-F98-2's fallback for the cache.
  - Recommendation: defer. The fallback is reached by one real read (443 ms) and tears under a kill. The journal is never worse: OLD or NEW at every kill point, and fresh to the door.
  - Break test: §4, and the mutation that restores `in_place` goes red.
- **R-CL351-2 (PROVISIONAL, IN FORCE AWAITING PRESENTATION).** A pair the door finds mixed is a MISS: the caller refetches and republishes, and the event is recorded.
  - Alternative: serve the CSV (it is whole) and drop the sidecar.
  - Recommendation: the miss. Addendum 132's disposable-cache ruling ("delete freely, it refetches on demand") already gives a missing pair this meaning. Alagappan (A) is why it is never a refusal. A mismatch today is 0 of 4,016.
  - Break test: the DOOR arm and the refetch test.

## 7. Break test before adopting

- **Reused holdout, hindsight labels, small N per cell:** none. Nothing is fitted. The thresholds were fixed before the first run: J5's 10x and J7's 15 (24 measured at HEAD).
- **Uncounted trials:** two gate runs before the record, both stated.
- **Cost differences:**
  - a deferral costs readers outside the door staleness until the next door read or publish (measured lag);
  - the shared opener costs one extra `CreateFileW` per read;
  - the door hashes only on the trigger, at about 16 ms per MB, measured.
- **A settled ruling re-opened:** none ruled. R-F98-2 is a provisional awaiting presentation, narrowed by R-CL351-1 and sent with it. Addendum 132 is applied, not changed.
- **An existing module duplicated:** none. The census reuses F98's `loop_reach` and `_mode`. The opener is F52's `open_shared`.
- **Scenarios the research covers that the build misses:**
  - memory-mapped or antivirus holders (§8);
  - a non-NTFS volume, where the POSIX class falls back to `os.replace`, which also never writes in place;
  - power loss (F98's E2, unchanged).

## 8. Known gaps, carried

- A reader this census cannot see (a path through an attribute or a callable, or a program outside the loops such as Excel or antivirus) still defers a publish. It is named by the deferral record's `holders`.
- Readers outside the door read the OLD pair while a publish is deferred, until the next door read or publish. The plant's alternative was a torn file.
- CL-359 (F103): joint consumers of the CSV and the sidecar read at two moments without a digest check. Pre-existing; logged.
- An OWED census declaration never reads stale. It is removed by a dated edit once the line is at HEAD.
- A kill after a staged temp is written and before its rename leaves an orphan `<file>.pending.<pid>.tmp` (F98's carried limit). Nothing reads it.
