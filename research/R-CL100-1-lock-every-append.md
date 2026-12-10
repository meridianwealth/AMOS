# R-CL100-1 — CL-100's "name the multi-writer stores": lock every append and name the exceptions, or name the stores? (F200, session A15, 2026-12-10)

**Four-step: step 1 of 4**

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
