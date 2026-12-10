# R-CL100-1 — CL-100's "name the multi-writer stores": lock every append and name the exceptions, or name the stores? (F200, session A15, 2026-12-10)

Session A15, worktree wt-A15, built on af91a9f2. Cluster
F200-MULTI-WRITER-APPEND-CENSUS, row CL-100.

**Why this note exists.** Addendum 1359 (2026-11-19) carried R-CL100-1 as a PROVISIONAL self-resolved
reading and cited `research/R-F200-multi-writer-append.md` §7 and §10 as its break-test. The close
F200-20261119T174121Z-306 came back NOT_CLOSED on check A: *"R-CL100-1: self-resolved, and no note the build
cites carries it, so its four steps are not shown"* (F272 / CL-1043). This note runs the ruled four steps on
that reading. The build it rests on (`open_append`, `append_census`, 107 moved sites) landed at afb6ac14 and
is not re-built here.

**The reading under test.** CL-100's open half, in its 2026-11-17 status: *"Open: no census names the stores
with more than one appending process; about 60 bare append writers remain"*. R-CL100-1 answers it by locking
EVERY store append and naming only the exceptions, *"because the writer count of a store is not computable
from the code"* (addendum 1359).

## 1. Route (R4)

Carried from `research/R-F200-multi-writer-append.md` §1, not re-run: answered at step 2, the failing thing's
own docstring (`adaptive_apex/governance/locked_append.py`: *"a writer that does not is the exposure, and
`CL-100`'s row names the stores that still have one"*), with step 5's measurement. The defect claim survives.

## 2. Step 1: each option broken alone on our stores

Measured on this tree (af91a9f2) and on the live stores
(`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data`, read-only), 2026-12-10, by
`research/measure_r_cl100_1_options.py` and `scripts/mc_f200_append_lock.py --seed 20261210`.

**The options.**
- **O1. Lock every store append; the census names only the exceptions** (the reading built at afb6ac14).
- **O2. Name the multi-writer stores from the code, and lock only those** (the row's words, taken literally).
- **O3. Name the multi-writer stores from what the stores record** (a runtime census of who wrote each row).
- **O4. Leave it as I53 left it**: the four health stores locked, every other append bare.
- **O5. One writer process per store**: other processes send it records, and only it opens the file.

**O4, broken.** The attack re-run today, 4 processes x 300 rows to one file, seed 20261210 (fresh): bare
single-write arm 117 torn, 206 lost of 1,200; bare split-record arm 361 torn, 490 lost. The 2026-11-19 runs
(seeds 20261119, 20261120) lost 170-468. The loss is real on this machine on every seed run. O4 does not hold.

**O2, broken.** The census reads 236 append sites today. For each, the measure classes the PATH expression by
where it comes from:

| Path comes from | Sites |
|---|---|
| a parameter of the enclosing function, or `self` (the CALLER picks the store) | 180 |
| a local the AST does not resolve | 19 |
| constants and module-level names only (the store is readable from the code) | 37 |

So the code names the store at 37 of 236 sites (16%). At the other 199 the store is chosen at run time by a
caller, and the caller set is itself open: the executor launches scripts on request, and sessions run the same
tools as the loops (R-F200 §4: library appenders sit under up to all 15 loops). A writer count for a store is
the number of PROCESSES that can reach a site with that path at once. The code supplies neither half for 84%
of sites. O2 cannot name the stores it would need to lock. A wrong single-writer call is a silent loss, so O2
fails closed only by locking everything, which is O1.

**O3, broken.** 186 live stores, 2,481,229 rows. 29 stores carry any writer-identity field (`session`,
`writer`, `pid`, `loop`, `source`, `by`, `host`); 22 of those show 2 or more distinct values. Examples:
`health/harness_runs.jsonl` (50+ pids), `governance/close_queue.jsonl` (26 sessions, 50+ pids),
`loop_state/bg_events.jsonl` (50+ pids, 2 loops), `governance/fold_claims/claims.jsonl` (50+ sessions). This
shows multi-writer stores are real. It does not name them: **157 of 186 stores (84%) record no writer at
all**, so the runtime census is silent exactly where the code census is. O3 also names a store only after it
has already had two writers, which is after the loss can have happened. The limit: a `source` or `by` value is
a proxy for a process, not a process id.

**O5, broken.** 168 files hold append sites. A single-writer design routes every one through a writer process,
a protocol and a start-up order. When that process is down, the record is either lost or the caller blocks,
which is the loss O1 avoids by holding a lock for one record. It duplicates nothing in the estate, and nothing
in the estate runs a writer service today. It changes every store's write path, not just its locking. It is
bigger than the defect.

**O1, broken.** The census reads 0 FINDINGS and 0 stale declarations today, three weeks after it landed: 193
LOCKED, 10 lock handles, 33 DECLARED (7 OWN_LOCK, 5 NO_WRITE, 6 SINK, **13 OWED**). The estate pin held. Where
it breaks:
- **The 13 OWED sites are still bare**: 10 in `scripts/loop_background.py` (A3's F176 claim) and 3 in A14's
  `false_alarms.py` and `freeze_board.py`. They are named, but they still lose rows under the attack.
- **Cost.** Today, one process: bare 943.8 us, `open_append` 2,623.5 us per append. Every append pays it,
  including the 37 whose store has one writer.
- **It locks, it does not name.** Read literally, the row asked for a list of stores. O1 returns a list of
  sites that are NOT locked. That only answers the row if no single-writer claim is ever needed.
- **Crash atomicity** is out of scope (R-F200 §6, Pillai et al.): the lock serialises writers and does not
  fsync.

## 3. Step 2: sources, fetched and quoted from full text

Fetched 2026-12-10 by a research leg in this session, full text. Grades by addendum 411's scale.

| Grade | # | Source (for B: what the publisher sells) | Verbatim | Bears on |
|---|---|---|---|---|
| A | S1 | POSIX.1-2024 `write()`, The Open Group, https://pubs.opengroup.org/onlinepubs/9799919799/functions/write.html (normative standard) | "the file offset shall be set to the end of the file prior to each write" and "no intervening file modification operation shall occur between changing the file offset and the write operation"; "This volume of POSIX.1-2024 does not specify the behavior of concurrent writes to a regular file from multiple threads," ... "except that each write is atomic"; "Writes of greater than {PIPE_BUF} bytes may have data interleaved, on arbitrary boundaries," | O4: the promise is per `write()` call on a POSIX system. It does not reach Windows, and not a record that a buffered text handle sends as several writes |
| B | S2 | Microsoft C runtime `_open`, https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/open-wopen (Microsoft sells Windows and Visual Studio) | "`_O_APPEND` \| Moves the file pointer to the end of the file before every write operation." | O4: no atomicity or cross-process promise on our platform |
| B | S3 | Win32 `WriteFile`, https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-writefile (same seller) | "Although a single-sector write is atomic, a multi-sector write is not guaranteed to be atomic unless you are using a transaction" | O4: sector atomicity is about the disk, not where an append lands |
| B | S4 | Win32 `LockFileEx`, https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-lockfileex (same seller) | "If a process terminates with a portion of a file locked or closes a file that has outstanding locks, the locks are unlocked by the operating system. However, the time it takes for the operating system to unlock these locks depends upon available system resources." | O1: a killed holder leaves no stale lock, but the release can lag, which the 30 s timeout absorbs |
| B | S5 | Python `msvcrt`, https://docs.python.org/3/library/msvcrt.html (the PSF sells nothing; project documentation, not measurement) | LK_LOCK: "If the bytes cannot be locked, the program immediately tries again after 1 second. If, after 10 attempts, the bytes cannot be locked, OSError is raised." | O1: a lock wait has a bound and raises, never loses silently |
| B | S6 | Python `io`, https://docs.python.org/3/library/io.html (same) | BufferedWriter flushes "when the buffer gets too small for all pending data;" ... "when the `BufferedWriter` object is closed or destroyed." | O1's design: the lock is held until the handle closes, not only around one write call |
| B | S7 | Python Logging Cookbook, https://docs.python.org/3/howto/logging-cookbook.html (same) | "logging to a single file from _multiple processes_ is _not_ supported, because there is no standard way to serialize access to a single file across multiple processes in Python." and "one way of doing this is to have all the processes log to a `SocketHandler`, and have a separate process which implements a socket server which reads from the socket and logs to file." | O5 is the standard library's own recommendation for one log; it gives no loss figures and no comparison with a file lock |
| C | S8 | **Argues the other way.** Chris Wellons, "Appending to a File from Multiple Processes", 2016-08-03, https://nullprogram.com/blog/2016/08/03/ (personal blog, sells nothing; no test matrix) | "opening a file with the `O_APPEND` flag will guarantee that writes always safely append"; "On Win32, writes on local files up to the underlying drive's sector size (typically 512 bytes to 4kB) are atomic." | Argues O4 is safe. **Refuted on this machine for Python text appends**: step 1's bare arms lose 206-490 of 1,200. Its own limit: "not all filesystems are POSIX-compatible". Never leaned on (grade C) |

No source was read from an abstract only; none is marked NOT USED. The research leg could not confirm S8's
quotes character for character against the raw page (its fetch tool extracted them), and S1's two O_APPEND
phrases came back as fragments, not one sentence. Both are stated here as limits.

**What the sources decide.** On A: a POSIX append is atomic per `write()` call and promises nothing about a
record sent as several writes, nor anything on Windows. On B: our platform's append is a move to the end before
each write, with no cross-process promise; an OS lock is released when its holder dies; and the standard
library's answer for many processes and one file is either a lock it says Python lacks, or one writer process.
**No source measures the lock against the single writer**, so that choice rests on our own step 1 (O5's
reach: 168 files) and not on literature.

## 4. Step 3: options refined, and the recommendation

**Refinements tried, each against step 1 and step 2.**
- **O2', exempt only the 37 sites whose store the code CAN read.** It saves about 1.7 ms on each append at those
  sites. It still needs a single-writer claim for each of those stores, and a readable path does not make one:
  the same script runs as a daemon and under a session's hand, and `governance/close_queue.jsonl`, written
  from fixed paths, carries 26 sessions and 50+ pids in its own rows (step 1). A wrong exemption is a silent
  loss, and the saving is not worth it. Dropped.
- **O3', the store-side census kept as a cross-check, not a gate.** It cannot name the 157 stores that record
  no writer, and it names a store only after the second writer has run. As a WARNING beside O1 it adds
  little, because under O1 a multi-writer store is already safe. Not built. Named as a leftover.
- **O5', one writer process only for the hottest store.** No store's append rate is shown to need it (the cost
  measured in step 1 is per append, at today's rates), and S7's pattern is aimed at one log, not 186 stores.
  Not pursued.
- **O1 with its two named breaks.** (a) The 13 OWED bare sites: they stay named in `DECLARED_SITES` with their
  holder, and they leave when A3's F176 and A14's F201 claims land. That is a hand-off, not a change to the
  reading. (b) The cost, 2.8x per append (943.8 against 2,623.5 us): paid at every append, measured, and
  bounded per record (pre-mortem 1 in R-F200 §9).

**Recommendation: O1, keep it as built (afb6ac14).** The reason, in one line: **the row asks to name the
stores with more than one appending process, and neither the code (store unreadable at 199 of 236 sites) nor
the stores (no writer recorded in 157 of 186) can name them. So the only honest name is "every store", and
the census lists the exceptions by site.** A single-writer claim is never needed, so a wrong one can never
lose a row. On S1, S2 and S7: no platform promise covers a record written in several writes, the standard
library gives a lock or one writer as the only routes, and the lock reaches all 168 files without a new
service. S8, which argues no lock is needed, is refuted by step 1's loss on this machine.

**What would change it.** A store whose append rate makes 2.6 ms per append matter, which would argue for O5'
on that store alone; or a writer field carried by every store, which would make O3 a full census.

**Break-test of the recommendation** (addendum 411's seven items):
- **Reused holdout / hindsight labels / small N per cell:** no statistical claim. The loss arm is 1,200 rows
  per seed, and its RED is large ~~(206-490 lost)~~ *(corrected 2026-12-10 after verify_claims read it WRONG against the gate record: 206-490 lost is step 1's run at seed 20261210; the gate's three seeds lost 236-548, section 6)*.
- **Uncounted trials:** five options, each reported; three refinements, each reported.
- **Cost differences:** measured (step 1).
- **A settled ruling it re-opens:** none. I53 / addendum 582 ruled the lock; O1 extends its reach.
- **An existing module it duplicates:** none. `open_append` sits beside `append_line` and shares its
  `<path>.lock`; the census reuses F98's `store_write_census.write_sites`.

## 5. Step 4: pre-registration (committed alone, before the gate)

**Gate:** `scripts/mc_r_cl100_1_lock_every_append.py`, committed ALONE after this pre-registration. It runs the
EXISTING gate `scripts/mc_f200_append_lock.py`, pinned here by its git blob **914a9b35**, which is the gate
under test and is not edited. It imports the step-1 measure `research/measure_r_cl100_1_options.py` as
committed at c195710b.

**Worlds.**
- **Census worlds.** A sample of 40 files per seed from `append_census.files()`. Each gets two plants on the
  same path, the file's own source with one function appended. RED: a bare
  `with open(path, "a", encoding="utf-8") as fh: fh.write(...)` whose `path` is a PARAMETER, the shape O2
  cannot read. GREEN twin: the same function through `open_append(path, "a", encoding="utf-8")`.
- **Loss worlds.** `mc_f200_append_lock.py --seed S` at each seed: 4 processes x 300 rows, bare and locked arms
  on the same writers and draws.

**Seeds.** Fixed: 100 and 20261119. Fresh: a 32-bit integer drawn from the OS at run time and printed in the
record. The run day is not used as a seed, because 20261210 already ran in step 1.

**Pass criteria, fixed now:**
- P1: the census reads the RED plant as a FINDING in 40 of 40 files on every seed.
- P2: the census reads the GREEN twin as LOCKED, with no new FINDING, in 40 of 40 files on every seed.
- P3: O2's reading (the step-1 classifier) calls the RED plant's store unreadable (PARAM) in 40 of 40 files.
  Materiality: on the whole tree, at least half of all append sites have a store the code cannot read
  (PARAM or LOCAL). Below half, O2 is viable for most sites, and that is the finding.
- P4: on every seed, some bare arm loses or tears at least one row, AND every locked arm reads 0 torn and 0
  lost.
- P5: the whole-tree census reads 0 FINDINGS and 0 stale declarations.

Any failed criterion is recorded as found, and the recommendation is not sent on a failed P1, P2, P4 or P5.
**Agreement** is read across the three legs: the stores (step 1), the sources (step 2), and this gate. The
record is written to `artifacts/mc_r_cl100_1/run_<run day>.json`.

## 6. Step 4: results (against the pre-registration a90770c0)

Gate `scripts/mc_r_cl100_1_lock_every_append.py` (ba1ac358), run once, 2026-12-10, on this tree at ba1ac358.
Record: `artifacts/mc_r_cl100_1/run_2026-12-10.json`. The gate under test, `scripts/mc_f200_append_lock.py`,
matched its pinned blob 914a9b35. Fresh seed 1906997142 (OS-drawn). **VERDICT GREEN on P1-P5.**

| Seed | P1 RED caught | P2 twin quiet | P3 plant unreadable to O2 | bare_single torn/lost | bare_split torn/lost | locked_split | locked_mixed |
|---|---|---|---|---|---|---|---|
| 100 (fixed) | 40/40 | 40/40 | 40/40 | 121 / 245 | 416 / 548 | 0 / 0 | 0 / 0 |
| 20261119 (fixed) | 40/40 | 40/40 | 40/40 | 103 / 236 | 317 / 422 | 0 / 0 | 0 / 0 |
| 1906997142 (fresh) | 40/40 | 40/40 | 40/40 | 132 / 276 | 383 / 504 | 0 / 0 | 0 / 0 |

- **P3 materiality:** 201 of 236 sites (0.852) have a store the code cannot read, against the 0.5 bar.
  *Disclosed:* step 1 read 199 of 236 by running the measure directly. The gate imports it, and the measure's
  builtin-name test reads `dir(__builtins__)`, which is a module when run and a dict when imported, so two
  sites class differently. Both readings clear the bar by a wide margin, and no criterion moves.
- **P5:** the whole-tree census reads 0 FINDINGS and 0 stale declarations.

**Simulation leg:** `scripts/mc_r_cl100_1_lock_every_append.py` (R24 literal; the existing gate
`scripts/mc_f200_append_lock.py` run under it at blob 914a9b35). RED reproduced on every seed (a bare append
with a caller-chosen path is a FINDING, and bare arms lose 236-548 of 1,200), GREEN held on every seed (the
twin is LOCKED, and locked arms lose 0). **Scenario coverage:** the sources' two failure shapes, a move to the
end that races (S2) and a record sent in several writes (S1, S6), are the bare_single and bare_split arms.
Crash atomicity is out of scope and stated (R-F200 §6).

**Agreement:** the three legs agree that the loss is real on this machine and that a lock held per record
closes it. The stores show 22 multi-writer stores by their own rows, the sources give no append promise on
our platform for a record sent in several writes, and the gate's locked arms lose 0 where bare arms lose
hundreds. **They disagree on whether the stores can be NAMED.** The row asked for a list, and S7 (one writer
per log) assumes the writers of a file are known. The code reads the store at only 35-37 of 236 sites, and the
stores record a writer in only 29 of 186. Our own two legs override the row's assumption, and the
recommendation (O1, lock every append and name the exceptions) stands on that disagreement. The live stores'
0 torn lines (R-F200 §4) against the gate's hundreds lost is the other disagreement. Both are true: the
exposure is latent at today's write rates and is not bounded at zero.

**Leftovers, named and not built.** The 13 OWED bare sites leave when A3's F176 and A14's F201 claims land.
O3', a store-side writer census as a warning, is not built.
