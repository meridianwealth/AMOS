# R-F52 — the executor's access errors, and the rewind the row did not name

*Cluster F52-EXECUTOR-ACCESS-DENIED, fault CL-153. Written 2026-10-08 by session
-40, before the build was adopted; amended in §6 by what the break test found.*

## 1. Station 1 — the row re-verified, and what it got wrong

CL-153 says the executor's cycle "ends in `PermissionError(13, 'Access is
denied')`, recurring, and nothing escalates it", and that "a signed operator
command that cannot run is a silent refusal". Measured against the code and the
stores (D, this session):

| claim | finding | how |
|---|---|---|
| "the cycle ends in" the error | **No — five failed CYCLES in 19 days.** `loop_executor.py` prints a line only when a poll has an error, an executed run or a torn ledger; at a 5 s poll that is 5 of ~330,000 polls. The error is RARE and TRANSIENT, not a standing state | `scripts/loop_executor.py` print condition; `data/runs/executor_run.log` 8 lines |
| which path is denied (the cluster note's question) | **Not a denied user-profile path. A Windows sharing violation on `os.replace`** of `executor_heartbeat.json` / `command_map.json`, both git-TRACKED and rewritten every poll; any `git status`/`git diff`/`git add` by the ~20 sessions in this tree hashes them | reproduced: a `git hash-object` loop failed 16 of 3,191 replaces (0.5%) with exactly `PermissionError(13, 'Access is denied')` |
| why the log could not say | `poll_once` recorded `repr(exc)`, and `repr(PermissionError)` drops `filename`, `filename2` and `winerror`; `str()` carries `[WinError 5]` and both paths | E1 in the scratch probe |
| the 2026-09-19 `'Permission denied'` variant | two executors writing ONE `.tmp` — B-079's ghost executor ran beside the managed one that day | reproduced: two writers on one tmp, 325 of ~4,200 writes `PermissionError(13, 'Permission denied')` |
| "a command that cannot run" | **Overstated for the transient case**: a failed poll is re-run 5 s later and the input is still pending. **Understated for the mid-run case**: a raise after the QUEUED row strands the run QUEUED forever (it has a row, so `pending_inputs` skips it; `reconcile_after_restart` never looks at queued), and a raise after EXECUTING strands it under the LIVE pid (reconcile reads other pids only) | code read, `execute` and `reconcile_after_restart` |
| "nothing escalates" | **Holds.** The error reached stdout only; the heartbeat said idle; no alert rule reads the executor | `adaptive_apex/alerts/rules.py` before this build |

**The finding the row does not state, and the more serious one:**
`data/runs/runs.jsonl` is TRACKED by git and is the executor's ONLY memory of
which commands ran. At HEAD `d6f113f` it held 3 rows; the disk held 6. The
2026-10-03 03:12 `git stash` (reflog `reset: moving to HEAD`; the session's own
record of 59 live stores rewound) took it back to 3, and the executor walked
VERIFIED `inp-pmu8cmo5y-1` AGAIN — the log line at 03:12:16 reads
`executed: [('run-inp-pmu8cmo5y-1', 'expired')]`, a row that is no longer in
the store because the path-by-path restore overwrote it. Only the envelope's
two-week age stopped a second execution. Charter R-C1's invariant 3 ("no nonce
is executed twice") was tested against adversarial ledgers, never against an
outside actor rewinding the store.

## 2. The three sources, reconciled

* **Code** — what ran: a single `os.replace` per write, no retry; a catch-all
  that turned every failure into one stdout line; the run store as sole
  idempotency memory.
* **Vault / charter** — what was intended (R-C1): invariant 3 (no double
  execution), invariant 7 (`poll_once` never raises), the "Die" scenario
  (a dead pid). Invariant 7 was HONOURED and that is exactly how the error
  was swallowed: "never raises" was satisfied by "never tells". The intent
  never contemplated a failed write under a LIVE pid, nor a rewound store.
* **Research** — what is known (§3). Why they disagree: the design assumed
  POSIX rename semantics on a platform that does not give them by default,
  and assumed the store is only ever appended — an assumption git breaks for
  any tracked live file. Neither is a stale document; both are assumptions
  the platform overturns.

## 3. Graded sources

Grade in the first column. A = peer-reviewed and replicated, or the normative
specification of the vendor's own API, reproduced here; B = practitioner,
self-published (what they own is said); C = anecdote; E = pre-register.

| grade | finding | source |
|---|---|---|
| A | A rename onto a destination with ANY open handle MUST fail STATUS_ACCESS_DENIED (Win32 5), whatever its share mode — "If ... TargetLink.File.OpenList contains an Open with a Stream matching the current Stream, the operation MUST be failed with STATUS_ACCESS_DENIED." Reproduced here (WinError 5 under a Python reader and under `git hash-object`) | Microsoft, MS-FSA §2.1.5.14.11 |
| A | `FILE_RENAME_POSIX_SEMANTICS` with REPLACE_IF_EXISTS: "allow replacing a file even if there are existing handles to it" — reproduced here: succeeds when the reader shares DELETE, WinError 32 when it does not | Microsoft, `FILE_RENAME_INFORMATION` (ntifs) |
| A | `FILE_SHARE_DELETE` "allows both delete and rename operations"; a conflicting request fails ERROR_SHARING_VIOLATION | Microsoft, `CreateFileW` |
| A | CPython 3.14 `os.replace` is exactly `MoveFileExW(..., MOVEFILE_REPLACE_EXISTING)` — no retry, no POSIX path | CPython `Modules/posixmodule.c` `internal_rename` |
| A | "the entity must remember they have been processed. This knowledge is state." | Helland, *Life beyond Distributed Transactions*, CIDR 2007 |
| A | Rename looks atomic, but its ordering against data writes is file-system-specific; fsync matters (Linux FSes; NTFS not studied) — a DIFFERENT fault, stated not fixed | Pillai et al., OSDI 2014 |
| B | Git (Patrick Steinhardt, GitLab, 2024) moved its rename to POSIX semantics and KEPT a retry, "other applications may not [share delete] and may thus still cause sharing violations"; retry schedule 0/1/10/20/40 ms | git commit 391bceae; git-for-windows `compat/mingw.c` |
| B | Rust std 1.85 renames with POSIX semantics by default, falling back to MoveFileEx behaviour | rust-lang/rust#131072 |
| B | Python's `open()` cannot request FILE_SHARE_DELETE (issue open since 2012); the recipe is `CreateFileW` + `msvcrt.open_osfhandle` | CPython #59449; #90161 (eryksun) |
| B | Chromium retries its replace 5x100 ms, citing A/V scanners | `important_file_writer.cc` |
| B | Mercurial opens its own files sharing DELETE so renames work | `mercurial/win32.py`, `cext/osutil.c` |
| B | Message consumption "recorded before processing ... the message is effectively not delivered at all" — the at-most-once side; "Your partner may experience amnesia as a result of ... poorly managed durable state" | Helland, *Idempotence Is Not a Medical Condition*, ACM Queue 2012 (Helland: ex-Tandem/Microsoft architect, sells nothing here) |
| B | **CONTRARY:** graceful-fs deliberately FAILS FAST when the destination exists, because the EPERM may be a real permission fault; Go DECLINED share-delete-by-default (compatibility, TOCTOU) and its Windows maintainers held that retrying the rename is the whole answer | graceful-fs commit 90a96bc; golang/go#32088 |
| C | The CPython #90161 reporter "add[ed] retries with delay" and saw errors on BOTH sides | CPython #90161 |
| E | Whether a future Windows build gives `MoveFileExW` POSIX semantics (not on 26200) — pre-registered, not relied on | — |

CITED AND NOT QUOTED: Kleppmann, DDIA ch. 12 (end-to-end request ids) — only
secondary highlights were reachable; it shapes nothing here.

## 4. Own measurements (D, derived from data on this machine)

* E1: `os.replace` onto a destination held by a Python reader:
  `PermissionError(13, 'Access is denied')`, `str` = `[WinError 5]` + both
  paths, `repr` = neither.
* E4: `git hash-object` loop vs a 5 ms replace loop: 16 of 3,191 failed (0.5%).
* E5: two writers on one `.tmp`: `'Permission denied'` (CRT errno 13) and
  WinError 32 — the 2026-09-19 lines.
* E6: the contention window a git read causes: p50 2.0 ms, p99/max 32.7 ms
  (6,001 replaces) — the basis of the retry budget.
* The rewind: `git show d6f113f:data/runs/runs.jsonl` = 3 rows vs 6 on disk;
  reflog `2026-10-03 03:12:54 reset: moving to HEAD`; log line 03:12:16.

## 5. The design, and what each part answers

| part | answers | basis |
|---|---|---|
| POSIX rename, MoveFileEx fallback (`durable_replace._rename_once`) | git readers stop colliding at all | A (spec) + B (Git, Rust) + gate arm B: 0 lost, **0 retries** |
| bounded retry on WinError 5/32 only, Git's schedule + two doublings (311 ms) | a foreign brief reader (AV, indexer, any plain `open()`) | B (Git, Chromium) shaped; budget = ~10x the measured 33 ms worst window (D); the CONTRARY source kept it short and loud |
| reader opener sharing DELETE (`open_shared`, used by `runs_projection`) | the estate's OWN readers stop blocking | B (eryksun, Mercurial); gate arm C: 0 lost at full duty |
| `describe()` not `repr()` | the log names WHICH file | E1 (D) |
| per-pid temp file | two writers never share a tmp | E5 (D) |
| map rewritten only when changed | halves the replaces a reader can meet | a priori — the map is fixed per code version |
| heartbeat best-effort | a projection never strands a run | R-C1's own rule that the store is the record |
| write-ahead nonce journal, outside git (`executor_record`) | a rewound store can never re-run a command | A (Helland 2007) decides; B (Helland 2012) chooses AT-MOST-ONCE: a lost run is visible and re-signable, a second run of a signed command is not reversible |
| in-execute close + per-poll sweep + reconcile of QUEUED | no run stranded queued/executing; each says which side of the spawn it failed on | code read |
| `executor_faults.jsonl` + `alerts/rules.executor_faults` (P1) | "nothing escalates" | rules.py's own contract: attach a tier to a condition another module wrote |

## 6. Break test — what the first run REFUTED (recorded, not rewritten)

`scripts/mc_f52_executor_writes.py` was run before the design was final and
changed it twice:

1. **Pre-registered I2 was false.** It required the fix to "retry at least
   once" under the git reader. Measured: 0 retries in 1,861 writes — the POSIX
   rename does not collide with Git 2.53 at all. The conjunct asserted a
   mechanism the platform does not need; I2 now asserts no lost write, and the
   retry's exercise moved to I2b (a brief plain-open reader: 562 retries, 0
   lost).
2. **A full-duty plain-`open()` reader defeated the writer: 35 of 42 writes
   lost even with the retry** — L06's 99.4% again. Retry cannot outwait a
   reader that never lets go. So the ESTATE's readers were changed to share
   DELETE (arm C, the real `read_heartbeat` at full duty: 0 lost), and the
   FOREIGN case is a DECLARED DOMAIN (I8): the poll still completes and each
   refused write is a fault row naming the file — a cost, never a silence.

Seven checks before adoption:
* **reused holdout / hindsight labels / small N per cell** — not applicable:
  no statistic is fitted; every invariant is a count on a planted world.
* **uncounted trials** — the gate's two amendments are recorded above with the
  numbers that forced them.
* **cost differences** — none on the money path; the retry adds at most
  311 ms to a 5 s poll (pinned: under a tenth of it).
* **a settled ruling it re-opens** — none found. Addendum 536 ruled the alert
  TIERS; a new P1 source is an application, self-resolved and marked
  provisional. CL-131 (addendum 633) is the precedent for keeping live stores
  out of git; the journal follows it. `runs.jsonl` itself stays tracked (it is
  the record, by CLAUDE.md's C1 pointer) — untracking it would be a ruling.
* **an existing module it duplicates** — `governance/locked_append.append_line`
  is REUSED for both new stores; L06's pair lock was considered and not used
  because the main reader (git) cannot take it.

## 7. What this does NOT fix, said here so no reader infers it

* Every OTHER git-tracked live store in `data/` is as rewindable as
  `runs.jsonl` was (59 of them on 2026-10-03). This build protects the
  executor's idempotency only; the general class is logged as its own fault.
* No fsync anywhere (Pillai, A — a power-cut fault, different mechanism).
* `git clean -x` would delete the journal; the executor then falls back to the
  runs store alone.

**Agreement:** the three legs agree on the mechanism and on the remedy's
shape. The spec (A) predicts WinError 5 under any reader; our measurements (D)
reproduce it at 0.5% under git and the exact logged repr; the simulation
(`scripts/mc_f52_executor_writes.py`, GREEN on nine invariants, every plant
RED) confirms POSIX rename + share-delete readers + a bounded retry lose no
write under the estate's own readers. They DISAGREED once and the measurement
won: the practitioner sources (B) made retry central, and the simulation
showed it unnecessary for git and insufficient for a full-duty foreign reader
— so retry is kept as the margin and the domain is declared.
