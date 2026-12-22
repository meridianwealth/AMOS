# R-CL1490: the emit lock is held across a build that outgrew it (F120-NIGHTLY-OVER-ITS-LIMIT)

- **Session:** A6, worktree wt-A6, 2026-12-22.
- **Row:** CL-1490 (K10, F120), logged 2026-12-21 by A6 (vault `05-build/open-items.md`, row CL-1490; benchmark `FAULT_CLASS["CL-1490"] = "K10"`). Eng, no ruling.
- **Read at:** HEAD 4e8247f0 (wt-A6 synced to the trunk).

## Route (R4)

**The claim:** the emit lock no longer serialises emits. It is held across `build_l`, which runs for tens of seconds, while a waiter gives up after 3 s and emits unlocked, any caller after 30 s deletes the live holder's lock as stale, and the holder's release removes whatever lock is there.

**File and quote:** `adaptive_apex/reporting/l_emitter.py`, `_emit_lock_acquire(state_dir, wait_s=3.0, stale_s=30.0)`, docstring: *"Exclusive-create lock, bounded wait, stale recovery; on timeout the emit proceeds WITHOUT the lock (a loop is never blocked on reporting)."* `render_l` takes the lock before `obj = build_l(root, now)` and releases it in `finally`. `_emit_lock_release` is `os.remove(lock)` with no check of whose lock it is.

**Step 1 (our own data): the claim survives, as a latent fault.** `research/data/R-CL1490/measure_emits.py` over `data/health/command_headroom/emit_times.jsonl` (the watcher's per-seq record since CL-1476; output `measure_emits.json`): 21 emits, seq 32339 to 32359 with no gap, all on release r20261207-0ba5bb7. Wall time (L.json mtime minus `meta.emitted_at`) 15.6 s minimum, 19.0 s median, 141.1 s maximum. **All 21 exceed the 3 s wait. 3 exceed the 30 s stale age** (seqs 32339, 32340, 32343). No two adjacent emits' windows overlapped in these 20 hours. The trunk's `build_l` is slower than the live release's: 61.3 s on the live stores at b4b4d6ee (A2, dated note under addendum 1755). So the overlap has not been seen, and every emit is long enough to cause one.

**Step 2 (the failing thing's own docstring):** the lock's docstring states its purpose, *"two unlocked writers can mint EQUAL seqs, which the page reads as 'unchanged' and the checker as a stuck emitter"*, and states the timeout fallback. It says nothing about a build longer than the stale age. `_next_seq`'s docstring states *"the lock is what serialises, and `render_l` is the only caller."* The lock was sized (C1, 2026-09-19) when an emit took about 3 s.

**Step 4 (who consumes the value):** four `render_l` callers: `scripts/loop_tester.py` (each cycle, about hourly), `scripts/loop_executor.py` (after each state change), `scripts/run_health_watcher.py` (on filed alarms), and CMD-006 (`command_executor.py` COMMAND_MAP, `python -m adaptive_apex.reporting.l_emitter`, *"Witnessed by L.json's own seq advancing under the child"*). The page reads `meta.seq` (CR-023: a seq that goes backwards reads INTEGRITY).

**The step that answered:** step 1 together with step 2. The measured build is longer than both bounds, and the docstring's design assumed it was not. Clause (b) does not apply: the steps answered. Clause (c) does not apply: no declared gap.

## Differential

1. **The lock's scope is wrong: it covers the build, which needs no exclusion.** Evidence for: `build_l` is pure of the counter (its docstring, CL-112; pinned by `tests/test_emit_seq.py::test_build_l_is_pure_of_the_counter`). The only shared state is `emit_seq.txt` and `L.json`, both touched after the build. A lock around them alone is held for milliseconds.
2. **The bounds are wrong: 3 s and 30 s are too short for a minute-long build.** Evidence against making this the fix: any bound sized to the build grows with the stores (CL-1476 measured 71 s, then 172 s after one regression). Every caller would wait that long (the tester loop and the executor block on it), and a crashed holder would still block emits for the whole bound. Raising the bounds also adds a new number to a loop's path.
3. **Overlap is harmless, so there is nothing to fix.** Evidence against: two writers that overlap can each read the counter before the other writes, and both mint the same seq (`_next_seq`: *"A read-modify-write without the emit lock can still mint the same value twice"*). An older build that finishes last replaces a newer L.json. And a release that removes another writer's lock lets a third writer in during the second's write.

Candidate 1 explains the measurement and the docstring. Candidate 2 treats the symptom, and its cost grows with the stores. Candidate 3 is refuted by the code's own docstring.

## Gap

**What is missing:** (a) a lock scope limited to the counter and the write; (b) a check, under the lock, that the build about to be written is not older than the emit already on disk, because builds now overlap freely; (c) a release that removes only the releaser's own lock; (d) recovery of a lock whose holder process is gone, without waiting for the age bound.

**What the system does today in its absence:** every concurrent caller waits 3 s and then builds and writes unlocked. A caller arriving more than 30 s into a holder's build deletes the holder's lock. The holder's release deletes whichever lock is there. Two overlapping writers can mint an equal seq, and an older build can be written over a newer one.

## Classification

Not money, a venue order, the universe or compliance. Not a §51/§46.3 amendment, not an append-only rewrite, not an external send. **No new number:** the 3 s wait and the 30 s stale age stay as they are, and now bound a critical section of milliseconds. The fence compares two timestamps the emitter already writes. **Eng, no ruling, builds directly.**

## Pre-mortem

Assume this fix failed in a month. Why?

1. **The clock stepped back, and the fence skipped every emit.** `meta.emitted_at` is the local wall clock. After a backwards step, every new build is older than the stamp on disk, and the page goes STALE until the clock catches up. **Fixed in the build:** a stamp on disk later than the clock now reads fences nothing (twin T4).
2. **A pid was reused, and a live stranger's pid kept a dead holder's lock.** Covered by `promotion._pid_alive`, which reads a pid created after the lock was written as gone (CL-1078, LWN 794707). A stranger's pid that predates the lock and is still alive reads as running, so the lock waits for the 30 s age bound, as it did before. This is never worse than today.
3. **A pid this session may not open was read as gone, and a live holder's lock was stolen.** `promotion._pid_alive` reads a process it may not open as running (CL-1049/CL-1078: *"only 'no such process' reads as gone"*). Any exception reads as not gone.
4. **The fence's text comparison broke after a format change.** Both sides are written by `build_l` in one format (`%Y-%m-%dT%H:%M:%S`). A stamp that cannot be read fences nothing, so the emit is written as it was before. A format change to `emitted_at` would have to update this comparison. It is named in `render_l`'s docstring.
5. **CMD-006 read a skipped emit as a failure.** A build is skipped only when a newer emit has landed during it, so the seq has already advanced under the child. That is the witness CMD-006 reads.
6. **The import of `promotion` inside a loop pulled stores into the loop's reach.** The import is lazy, runs only when a lock is found already held, and `_pid_alive` reads the process table, not a store. The focused set includes the store-read census.

## Sources, graded

Every source below was read in full on 2026-12-22 (addendum 1833). Each was fetched raw into the session scratchpad, and its HTML was stripped to text.

| Grade | Source | Says | Use here |
|---|---|---|---|
| B | Kleppmann, M., *How to do distributed locking*, 2016-02-08, https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html (sha256 8cf7f237e65cdbba, read in full). The author sells *Designing Data-Intensive Applications* and takes Patreon support. | A lock with a timeout is a lease: *"if the GC pause lasts longer than the lease expiry period, and the client doesn't realise that it has expired, it may go ahead and make some unsafe change"*. The cure is a fencing token, where *"the storage server remembers that it has already processed a write with a higher token number (34), and so it rejects the request with token 33"*. For a single-node lock: *"conditional set-if-not-exists to obtain a lock, atomic delete-if-value-matches to release a lock"*. | **Shapes the build.** Our stale age is the lease. A holder past it keeps building (as measured, 3 of 21 emits). The fence is his token check, with the build's start time as the token. The release is his delete-if-value-matches. |
| B | Sanfilippo, S. (antirez), *Is Redlock safe?*, 2016-02-09, http://antirez.com/news/101 (sha256 6d5c568d83a2f6ce, read in full). The author wrote Redis and Redlock, and the post defends his own algorithm. **Argues the other way.** | Ordered tokens are *"unrealistic"* for most resources. A *"large random token"* with check-and-set is enough. *"the order in which the token was acquired, does not necessarily respects the order in which the clients will attempt to work on the shared resource"*. | **Taken in part.** The release uses a random token (uuid4) with check-before-delete, as he proposes. His ordering objection is why the fence orders by the BUILD's start, the state the emit describes, and not by when the lock was taken. |
| B | Git project, `lockfile.h` (master), https://raw.githubusercontent.com/git/git/master/lockfile.h (sha256 d2dcaea7993f13e3, read in full). Open source, sells nothing. | Git creates `<file>.lock` with `O_CREAT|O_EXCL`, writes the new contents into it, and renames it over the target, *"Readers do not block, but they are guaranteed to see either the old contents of the file or the new contents"*. A PID file beside the lock is optional (`core.lockfilePid`) and only diagnostic. | **Shapes the scope.** Git holds its lock for the write of the new contents, not for computing them. Our L.json is already written by private temp and rename (F52 / CL-153). The lock is narrowed to the same span. Git does not steal a lock by pid. We do, because a crashed loop must not stop the page, and `_pid_alive` is conservative in every unreadable case. |

No A source is used: no peer-reviewed study measures this pattern on one host. The decision rests on the code's own invariants (CL-112's purity, CL-201's counter) and on our measurement. The B sources shape the mechanism, and none of them carries the decision.

## Reconciliation

- **Code** (what runs): one lock covers build, gate, mint and write, with a 3 s wait, a 30 s stale age, and a release that removes any lock.
- **Vault / ledger** (what was ruled): CR-023 (seq monotone, read by the page), CL-201 (counter never reset), CL-112 (build pure of the counter; the mint happens only once the emit is certain). None of them asks for the build to be under the lock. CL-112 moved the mint AFTER the build precisely so that a build is not a writer.
- **Research:** a lease that expires under a running holder gives two holders, and the cure is to fence the write and to release only your own lock (Kleppmann, antirez). Hold the lock for the write, not for the computation (git).

**Where they disagree, and why:** the code's scope is from C1 (2026-09-19). CL-112 (2026-10-09) made the build pure but left the lock where it was. This is the **stale-design** cause: a sound design whose premise (a 3 s emit) the stores outgrew. No ruling is re-opened.

## Measured on this tree

- `research/data/R-CL1490/measure_emits.json` (live store, read-only, 2026-12-22 17:0xZ): above, Route step 1.
- `research/data/R-CL1490/plants_on_head_4e8247f0.txt`: the planted run on HEAD 4e8247f0, before the fix. P1 to P4 FAILED, and T1 to T3 passed.

**Simulation leg (planted run):** tests/test_cl1490_emit_lock_scope.py

No figure, threshold or policy moves (the 3 s and 30 s stay, and the fence compares two existing stamps), so there is no Monte Carlo. Four plants were RED on 4e8247f0: P1 the lock held during the build, P2 a release that removes another writer's lock, P3 a dead holder's lock not taken, P4 an older build written over a newer one. Four twins: T1 a live holder's fresh lock is waited on and kept, T2 a newer build is written with the next seq, T3 a same-second tie is written, and T4 a stamp from after a clock step back fences nothing. The twins pass on both sides. After the fix, 8 of 8 pass. The existing lock and seq tests (`tests/test_command_executor.py` emit-lock tests, `tests/test_emit_seq.py`) pass unchanged.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** not applicable. No estimator, no trial and no cost.
- **A settled ruling it re-opens:** none. CR-023, CL-201 and CL-112 hold. The mint stays under the lock and after the gate, and the counter is unchanged.
- **An existing module it duplicates:** `tools/capability_inventory.py --check "pid alive"` and `--check "stale lock"` match nothing. A Grep of `adaptive_apex/` for liveness helpers finds `promotion._pid_alive` (CL-1078), `gate_slots._pid_alive` (which wraps it), `build_progress.pid_alive`, `session_identity.is_alive` and `loop_record.process_alive`. The build REUSES `promotion._pid_alive`, the one the others defer to, and adds no liveness code of its own. Nothing else in the estate locks the emit (`emit.lock` appears only in `l_emitter.py` and two tests).
- **Could the fence drop a real emit?** Only when a strictly newer build has already been written, so the page already shows a newer state than the skipped one. A tie is written (T3), and a stamp from the future is not a fence (T4).

**Agreement:** the code's own invariants (a pure build and a locked mint), the ruled seq contract and the research agree that the lock should cover the mint and the write only, that a writer should release only its own lock, and that a write which may arrive late must be fenced. They disagree only on stealing by pid: git never does, and we do. We do because a crashed loop must not freeze the page, and the liveness reading used is the estate's conservative one. The measurement shows the fault latent (no overlap in 21 emits) with every emit long enough to cause it. It does not show harm already done, and this note does not claim any.

## What the mechanism does that the check does not require (R3)

The row names the lock's two bounds. The mechanism changes neither of them. It moves the build out of the lock, so that every caller (the tester loop, the executor, the watcher and the CMD-006 button) waits milliseconds at most and never builds unlocked because it timed out. It fences the write, so that overlapping builds, which are now allowed, cannot replace a newer L.json with an older one. It makes the release owner-checked, and recovers a crashed holder's lock at once rather than after 30 s. All of this holds whatever the build's length becomes as the stores grow, which no choice of bound would do.

### Break test F120-NIGHTLY-OVER-ITS-LIMIT#2
- attack the check's own claim :: `tests/test_cl1490_emit_lock_scope.py::test_plant_p4_an_older_build_is_not_written_over_a_newer_emit`
- include files I did not write :: `tests/test_command_executor.py::test_emit_lock_is_exclusive_bounded_and_recovers_a_stale_lock`
- vary the world size :: NOT PERFORMED
- try the obvious fix and show it is wrong :: `research/R-CL1490-emit-lock-scope.md`
- run it where I did not write the tests :: `research/data/R-CL1490/focused_4e8247f0_plus_build.txt`
- reproduce on the unchanged code first :: `research/data/R-CL1490/plants_on_head_4e8247f0.txt`
- walk it on the AST, not on a string :: NOT PERFORMED

(*Dated addition, 2026-12-22, session A6:* "vary the world size" was not performed: no concurrency stress with N writers was run, and the plants are deterministic. "Try the obvious fix" is the Differential's candidate 2, raising the bounds, refuted on its own terms above. "Walk it on the AST" does not apply: no static reading is involved. #1 was an accidental duplicate prescribe in the same minute.)
