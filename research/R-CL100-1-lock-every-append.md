# R-CL100-1 — CL-100's "name the multi-writer stores": lock every append and name the exceptions, or name the stores? (F200, session A15, 2026-12-10)

**Four-step: step 2 of 4**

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

| # | Grade | Source (for B: what the publisher sells) | Verbatim | Bears on |
|---|---|---|---|---|
| S1 | A | POSIX.1-2024 `write()`, The Open Group, https://pubs.opengroup.org/onlinepubs/9799919799/functions/write.html (normative standard) | "the file offset shall be set to the end of the file prior to each write" and "no intervening file modification operation shall occur between changing the file offset and the write operation"; "This volume of POSIX.1-2024 does not specify the behavior of concurrent writes to a regular file from multiple threads," ... "except that each write is atomic"; "Writes of greater than {PIPE_BUF} bytes may have data interleaved, on arbitrary boundaries," | O4: the promise is per `write()` call on a POSIX system. It does not reach Windows, and not a record that a buffered text handle sends as several writes |
| S2 | B | Microsoft C runtime `_open`, https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/open-wopen (Microsoft sells Windows and Visual Studio) | "`_O_APPEND` \| Moves the file pointer to the end of the file before every write operation." | O4: no atomicity or cross-process promise on our platform |
| S3 | B | Win32 `WriteFile`, https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-writefile (same seller) | "Although a single-sector write is atomic, a multi-sector write is not guaranteed to be atomic unless you are using a transaction" | O4: sector atomicity is about the disk, not where an append lands |
| S4 | B | Win32 `LockFileEx`, https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-lockfileex (same seller) | "If a process terminates with a portion of a file locked or closes a file that has outstanding locks, the locks are unlocked by the operating system. However, the time it takes for the operating system to unlock these locks depends upon available system resources." | O1: a killed holder leaves no stale lock, but the release can lag, which the 30 s timeout absorbs |
| S5 | B | Python `msvcrt`, https://docs.python.org/3/library/msvcrt.html (the PSF sells nothing; project documentation, not measurement) | LK_LOCK: "If the bytes cannot be locked, the program immediately tries again after 1 second. If, after 10 attempts, the bytes cannot be locked, OSError is raised." | O1: a lock wait has a bound and raises, never loses silently |
| S6 | B | Python `io`, https://docs.python.org/3/library/io.html (same) | BufferedWriter flushes "when the buffer gets too small for all pending data;" ... "when the `BufferedWriter` object is closed or destroyed." | O1's design: the lock is held until the handle closes, not only around one write call |
| S7 | B | Python Logging Cookbook, https://docs.python.org/3/howto/logging-cookbook.html (same) | "logging to a single file from _multiple processes_ is _not_ supported, because there is no standard way to serialize access to a single file across multiple processes in Python." and "one way of doing this is to have all the processes log to a `SocketHandler`, and have a separate process which implements a socket server which reads from the socket and logs to file." | O5 is the standard library's own recommendation for one log; it gives no loss figures and no comparison with a file lock |
| S8 | C | **Argues the other way.** Chris Wellons, "Appending to a File from Multiple Processes", 2016-08-03, https://nullprogram.com/blog/2016/08/03/ (personal blog, sells nothing; no test matrix) | "opening a file with the `O_APPEND` flag will guarantee that writes always safely append"; "On Win32, writes on local files up to the underlying drive's sector size (typically 512 bytes to 4kB) are atomic." | Argues O4 is safe. **Refuted on this machine for Python text appends**: step 1's bare arms lose 206-490 of 1,200. Its own limit: "not all filesystems are POSIX-compatible". Never leaned on (grade C) |

No source was read from an abstract only; none is marked NOT USED. The research leg could not confirm S8's
quotes character for character against the raw page (its fetch tool extracted them), and S1's two O_APPEND
phrases came back as fragments, not one sentence. Both are stated here as limits.

**What the sources decide.** On A: a POSIX append is atomic per `write()` call and promises nothing about a
record sent as several writes, nor anything on Windows. On B: our platform's append is a move to the end before
each write, with no cross-process promise; an OS lock is released when its holder dies; and the standard
library's answer for many processes and one file is either a lock it says Python lacks, or one writer process.
**No source measures the lock against the single writer**, so that choice rests on our own step 1 (O5's
reach: 168 files) and not on literature.
