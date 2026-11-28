# R-CL359 — a cache CSV and its sidecar are read as one pair

*Session adaptive-apex-oneclick-prod-18, 2026-10-29. Cluster F103-CACHE-PAIR-JOINT-READ, row CL-359 (tier 3), logged
by prod-49 during F98 / CL-351 (`research/R-CL351-cache-pair-journal.md` §3, §8). Handed by Hussain, "yes", relayed by
amos-assistant, and confirmed by Hussain in this session ("yes"). Gate: `scripts/mc_cl359_cache_pair_joint_read.py`.
Pin: `tests/test_cl359_cache_pair_joint_read.py`.*

## 1. The gap, named before the build (R3)

**What is missing.** The cache door (`market_data._read_cached`) reads a CSV under the pair lock, but returns only the
series. Nothing read the CSV and its sidecar together. Three consumers paired them anyway, by reading the second file
at a later moment, outside the lock, with no digest comparison:

- `trusted_series.trusted_reading`: the series from `get_bars`, then the sidecar three separate times
  (`load_provenance`, `_sidecar_bars`, `_basis_of`);
- `cache_provenance.census`: `rows_in` on every CSV, then every sidecar in `report`, so a whole census loop lay between
  a file's count and its record;
- `market_data.source_identity`: the series from the door, then `read_sidecar` later. CL-359's row names the module
  ("no pair-read entry point"); this reader is the same mechanism.

**What the system does in its absence.** A publish landing between the two reads pairs one vintage's series with
another vintage's record. Where both vintages have the same bar count, the length guard cannot see it. The R-TB-4 rule
then excludes bars by the wrong record, the identity names bytes the trial never stood on, and the census compares one
vintage's rows with another's trusted prefix. Nothing detects it, and the result reads as a measurement.

**What the mechanism does that the check does not require.**
- A joint consumer holding a series from the data layer reads the record that was read UNDER THE SAME PAIR LOCK as
  that series (`served_sidecar`), rather than re-opening the file. The digest check alone would only detect a mismatch
  and could not say which record belonged to the series.
- `read_pair` checks the digest always, not on the door's mtime trigger, and it is read-only: it finishes no pending
  publish, so the census can run in the suite without writing a live store.
- The count, the trusted prefix and the basis come from ONE record.
- A canonical-spelling sidecar still goes through `resolve_sidecar`'s ambiguity refusal.
- A cache file whose name is momentarily absent mid-publish is looked at again under the lock (§3, found by the gate).

## 2. Sources, graded

The grade is the first column. **A**: normative specification, vendor documentation or peer-reviewed. **B**:
practitioner documentation from maintainers (none sells a product here).

| Grade | Source | What it says, and what it decides or shapes |
|---|---|---|
| A | Berenson, Bernstein, Gray, Melton, O'Neil and O'Neil, "A Critique of ANSI SQL Isolation Levels", SIGMOD 1995 | Names READ SKEW (A5A): a reader sees x from one committed state and y from another, so a constraint between them reads violated, even though each read was of committed data. **Decides** the class: each file here is whole (CL-351), and the pair is still skewed. The cure they give is a consistent snapshot, which is what one lock acquisition is |
| A | Lamport, "Concurrent Reading and Writing", CACM 20(11), 1977 | A reader can obtain a consistent value without excluding the writer, by reading a version before and after and retrying on a change. **Shapes**: considered as the seqlock design (§5) |
| A | Linux kernel documentation, "Sequence counters and sequential locks" (seqlock.rst) | **Contrary to the re-read design**: readers retry while a write is in progress, and a reader can be starved by a frequent writer. The cache's publisher republishes about 20 times a second in the gate, so the loop would retry. **Decides** against seqlock as the main mechanism |
| A | Boehm, "Can Seqlocks Get Along With Programming Language Memory Models?", MSPC 2012 | **Contrary**: optimistic readers read data they may discard, and correctness depends on every field being read inside the window. Here the second file is read by other functions, so a version check around one function would not cover them. **Shapes**: the record is captured once and handed down |
| A | Microsoft, [MS-FSCC] 2.4.42.2 FileRenameInformationEx, FILE_RENAME_POSIX_SEMANTICS | "Any subsequent opens of the target name will open the renamed file", stated as SHOULD. **Shapes**: measured here (§3); the name is not always present during a publish |
| B | Git, Documentation/technical/racy-git.txt | A file changed within the same timestamp granularity as its recorded stat looks unchanged, so git re-hashes racily clean entries. **Decides** that the joint reader hashes always: the door's "CSV newer than its sidecar" trigger is an mtime comparison and passes a newer sidecar describing other bytes (pinned) |
| B | SQLite, "Atomic Commit In SQLite" §3 | A reader holds a SHARED lock across all its reads, so it sees one database state. **Shapes**: the pair is read under one acquisition, the same lock every publish takes |

## 3. Measured on our own stores (2026-10-29, HEAD 282eae98)

- **Before the build, CL-351's E2 (the row's own measurement):** share-delete readers joining the two files read 52
  mixed pairs in 12,683 reads under a publisher.
- **The vanished name (MEASURED, found by this gate):** under a publisher (175 publishes in 7 s), `os.stat` on the CSV
  raised FileNotFoundError 1,256 times in 512,917 calls, so `resolve_cache_read`'s `exists()` can read a present
  series as absent. The gate's twin read 2 of 755 served series as FILE_ABSENT on seed 7 before the fix, and 0 on every
  seed after it.
- **The live census, old against new (read-only, the live cache, two runs each):** both read 1,336 OK and 8 MALFORMED,
  0 PAIR_MISMATCH, 273 series past their trusted prefix. One series differed, LITE_US (2,833 then 2,834 rows), and
  each reading was self-consistent: a live publish landed between the runs. The new census took 29.1 to 29.7 s against
  47.3 to 50.2 s, because it reads each file once rather than counting it and then resolving and reading its sidecar
  separately.

## 4. Simulation (`scripts/mc_cl359_cache_pair_joint_read.py`; real processes, the real journal and lock)

One publisher process republishes two pairs through `market_data._publish`, alternating two vintages, while three reader
processes read for 12 s per arm. Pair S keeps 400 bars in both vintages (trusting 400 and 397), the case no length guard
sees. The plant in each arm is the PRE-FOLD code, loaded from git at 282eae98; the twin is this tree. Everything else
is identical. Fixed seeds 20261029 and 7, fresh seed 4242: **GREEN, 7 of 7 on all three** (the record under the
CL-359 gate folder in `artifacts/`, `run_2026-10-29_r2.json`).

| Arm | Plant (pre-fold) mixed / readings | Twin (this build) mixed / readings |
|---|---|---|
| TRUSTED | 511 / 1,142, 476 / 1,087, 441 / 1,086 | 0 / 1,175, 0 / 1,103, 0 / 1,100, every record SERVED |
| CENSUS | 106 / 4,973, 111 / 4,120, 116 / 3,810 | 0 / 1,958, 0 / 1,834, 0 / 1,664, 0 PAIR_MISMATCH |
| IDENTITY | 605 / 1,144, 503 / 1,108, 590 / 1,142 | 0 / 1,146, 0 / 1,123, 0 / 1,106 |
| REST | a hand-mixed pair: `read_pair` raises, the census reads PAIR_MISMATCH | a whole pair: AGREE, OK |

**Two amendments, made after a run and before the record, both stated.** The first two runs drew no consumer work
between the two reads (then a fixed 5 ms), and the TRUSTED and IDENTITY plants fired 0 or 1 times in about 2,400
reads. A debug run showed why: reader and publisher phase-lock through the pair lock, and each publish lands about
15 ms after the reader releases it, its files being flushed, so a short fixed delay always reads before the rename. The
work is now a seeded uniform draw on [0, 50 ms] per reading, the same in plant and twin; the loop's own work between
`get_bars` and `trusted_reading` is longer. P6's reading floor moved from 200 to 100 for the slower readers, before that
run's verdicts were read. **Amendment 3:** the first `--record` run, `run_2026-10-29.json`, is RED on P6 alone and stays
as written: on seed 7 the pre-fold census readers slowed the publisher to 49 publishes against P6's floor of 50, while
every mixing invariant held (plant 48 mixed, twin 0). Each arm was lengthened from 8 s to 12 s and the floor left
where it was. Five runs before the counted record, all stated. After the record, the REST arm's three temporary-file
writes moved from `write_text` to `durable_replace.write_texts` (the commit route's record-writer census counts any
`write_text` in a gate that names the artifacts folder); the arm re-run alone reads the same four values.

## 5. The design

- `market_data.read_pair(path)` → `PairRead`: the CSV text and the sidecar text read under one acquisition of the pair
  lock. A COMMITTED pending pair is served as the door serves it; an UNCOMMITTED one is ignored; nothing is written.
  Both sidecar spellings are read as `resolve_sidecar` reads them (OK / ABSENT / AMBIGUOUS). The digest of the text is
  compared with the sidecar's `content_digest` always: AGREE, NO_DIGEST (pre-F29, stated) or NO_SIDECAR, and a
  disagreement raises `CachePairMismatch`, recorded as a publish event.
- `market_data.served_sidecar(path)`: the door keeps the sidecar text it read under the same lock as the CSV it parsed,
  and a publish keeps the exact text it wrote, per path, in this process.
- `trusted_series.trusted_reading` takes the served record where the data layer served the file, else ONE read under
  the lock, and says which (`record_read`: served / separate). Count, prefix and basis come from that one record.
  `resolve_cache_read` re-checks an absent name under the lock where the pair's lock file shows it has existed.
- `cache_provenance.census` reads each pair once through `read_pair`; rows, record and spacing come from that read, and
  a mismatched pair reads PAIR_MISMATCH.
- `market_data.source_identity` reads the served record.
- `provenance.provenance_from_text` and `timestamps_from_csv_text` are `load_provenance`'s and `read_timestamps`' own
  rules over text a caller holds; the file readers now call them.

**Not taken: a seqlock re-read on disagreement** (the cluster note's second shape). It retries under a busy publisher
(the kernel documentation's starvation), and it cannot cover reads made by other functions (Boehm). **Not taken:
changing `get_bars` to return the record**: it has dozens of callers, and the served record gives the one consumer
that needs it the same guarantee.

## 6. Break test

Nine planted breakages, each RED, each source restored byte-identical (`tests/test_cl359_cache_pair_joint_read.py`, 18
tests):

| plant | result |
|---|---|
| the rule ignores the served record (the fault) | 1 failed |
| `read_pair` skips the digest comparison | 3 failed |
| the door does not keep the sidecar it read | 3 failed |
| a publish does not keep the text it wrote | 1 failed |
| the count is re-read from the file | 1 failed (it SURVIVED the first plant, whose two records shared a count; the plant was strengthened) |
| the identity reads the sidecar on disk | 1 failed |
| the census reads count and record apart again | 1 failed |
| `read_pair` finishes a pending publish (writes) | 1 failed |
| the vanished name is not looked at again | 1 failed |

Also checked: nothing is fitted and no threshold is chosen by a measurement; no settled ruling is re-opened (CL-351's
R-CL351-1 and -2 are applied, not changed); no module is duplicated (the door, the journal's `pending_state` and the
pair lock are reused).

## 7. Known gaps

- The served record is per process and per path, so it is the record of the NEWEST read of that file in the process.
  A consumer that reads one file twice and then asks about the first series gets the second's record. The loop takes
  the reading straight after `get_bars`, and the existing length guard still refuses a count that disagrees.
- A series that did not come from the data layer in this process (a test, a planted world) reads its record
  separately, with the window, and `record_read` says "separate".
- `read_pair` hashes the whole CSV, about 16 ms per MB (CL-351 §7). The census reads only the loader's candidate files,
  and measured faster than before overall.
- A deferred publish's reader outside the door still reads the old pair until the next door read or publish (CL-351
  §8, unchanged).

**Agreement:** the three legs agree on the mechanism. The A sources name the class (read skew) and its cure (one
consistent snapshot); the B sources say a stat-based trigger misses racy changes, so the joint reader hashes always.
The measurement shows the pre-fold readers mixing vintages under a real publisher (52 in 12,683 before; 441 to 605
per arm in the recorded gate) and the name itself vanishing mid-publish. The simulation shows the plant mixing and the twin at
0 on every seed, with the same publisher, lock and readers. They disagree once: the cluster note offered a seqlock
re-read, and the contrary A sources (the kernel's starvation, Boehm's coverage) argued against it, so the build reads
under the lock and hands the record down.
