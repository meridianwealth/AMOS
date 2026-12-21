# R-CL1476: a run-room command's limit is watched by nothing, so the export button's margin shrinks unseen until a run times out (F120-NIGHTLY-OVER-ITS-LIMIT)

Session A6, worktree wt-A6, 2026-12-21. Row CL-1476 (`05-build/open-items.md`),
logged by session A2 and joined to F120-NIGHTLY-OVER-ITS-LIMIT. One ask,
**R-CL1476-1**: what the watch reads, and the line at which it warns. Research
only until section 4's pre-registration is committed.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/command_executor.py`
COMMAND_MAP CMD-006: `"<charter>/state/L.json", 120,` and, in
`_execute_journalled`, `common = {"rc": res["rc"], "dur_s": dur, "ended_at": ended_at}`.
The run's duration is written beside its limit and nothing compares the two.

1. **Our own cached data.** The live run store `data/runs/runs.jsonl` (75 rows,
   read 2026-12-21) holds two runs with a duration in three months: CMD-006
   verified in 3.248 s and CMD-007 in 2.587 s, both on 2026-09-19. Every other
   row is `expired` (35 CMD-006, 34 CMD-007). The button is almost never
   pressed, so a watch over run rows alone has nothing to read.
2. **The failing thing's own docstring.** `run_child` kills the child at
   `timeout_s`; `_execute_journalled` files a timed-out run `failed` with
   `why: timeout`. Both say what happens AT the limit. Neither says anything
   about approaching it.
3. **The provenance and its scope.** The 120 s was set in the charter repo's
   C1 executor build (commit 9ae040f4, OneClick addendum 323, 2026-09-19); its
   note `R-C1-executor` lives in the charter repo, not this tree. The one live
   run that day took 3.248 s, so the limit was about 37 times the emit then.
   Its scope is the emit of that day, not the emit of today's stores.
4. **Who consumes the value.** Three readers. The run room's button (a
   timed-out run is a failed export). `tests/test_command_executor.py::test_cmd_006_end_to_end_emits_into_a_temp_charter_and_verifies`,
   the only place the limit has actually bitten (CL-1342's red on F58's,
   F150's and F132's closes). And, not named on the row, every in-process
   `render_l` caller (`scripts/loop_executor.py` `_emit`,
   `scripts/run_health_watcher.py`, the loops): they run the same `build_l`
   with no limit, so they never fail, but they are the emit that actually runs
   all day.
5. **The store that records what actually happened.** The charter's
   `state/L.json`: `meta.emitted_at` is stamped from `now` at the START of
   `build_l` (`l_emitter.py` `build_l`, `"emitted_at": time.strftime(..., time.localtime(now))`),
   and the file's mtime is the moment `render_l` replaced it. Their difference
   is the last emit's own wall time. Measured in 1.1.
6. **The ledger.** The dated note under addendum 1755 (A2's cure, b4b4d6ee)
   records 71.4 s at ec7336c0^, 172.4 s at 26d5ab34 and 61.3 s at b4b4d6ee for
   `build_l` alone against the live stores with the charter in a scratch dir.
   No ruling covers a warning line on a command limit.
7. **External research.** Section 2.

The routing answered at step 5: the defect claim SURVIVES. The limit is real,
nothing reads the margin, and the store shows the margin is already gone (1.1).

### 1.1 Measured on this tree (live charter, read-only, 2026-12-21)

- `C:\dev\AdaptiveApex\apex_wiring_charter_v41\charter\state\L.json`: seq
  32339, `meta.emitted_at` 2026-12-21T20:44:25 (machine local time is UTC,
  `time.timezone` 0), file mtime 20:46:46 UTC. **The last emit ran about
  141 s, past CMD-006's 120 s limit.** A button run started then would have
  timed out. This is one sample; the sampling run in 1.3 gives the spread.
- The child's own overhead is small: `python -c "import adaptive_apex.reporting.l_emitter"`
  took 0.13 to 0.15 s over three runs, so the button's time is the emit's
  time plus at most the lock wait (`_emit_lock_acquire` waits 3.0 s, then
  proceeds without the lock).
- A2's in-isolation 61.3 s and today's live 141 s differ by more than two
  times. In isolation nothing else builds; live, the loops, the watcher and
  the executor each call `render_l`, and the lock gives up after 3 s, so
  builds overlap. The live figure is the one a button run would meet.

### 1.2 A second defect found on the way (logged, not built here)

`l_emitter.py` `_emit_lock_acquire(state_dir, wait_s=3.0, stale_s=30.0)`:
*"on timeout the emit proceeds WITHOUT the lock (a loop is never blocked on
reporting)"*, and a lock older than `stale_s` is removed by the next writer.
The lock is held across `build_l`, which now runs 61 to 141 s. So every
concurrent emitter gives up after 3 s and builds unlocked, and any writer
arriving after 30 s deletes the live holder's lock as stale. The exclusivity C1
built the lock for (CR-023's seq, CL-201) assumed a build of a few seconds.
This is logged through the door as its own row; it is not CL-1476's gap.

### 1.3 R-CL1476-1, the options, each broken alone

**What the watch reads.**

- **R1, the run store only** (the row's literal reading: each terminal run's
  `dur_s` against its runner's `timeout_s`). Broken on the store: two runs in
  three months. CL-1342's 172 s overrun was never a run; it was a test red.
  R1 alone would have read nothing then and reads nothing now.
- **R2, the emit's own wall time as L.json records it** (mtime minus
  `meta.emitted_at`), read against CMD-006's `timeout_s`. It needs no new
  writer: both stamps already exist. Broken alone: it is one sample, the last
  emit, at whatever load that emit met; and it is specific to CMD-006.
- **R3, R2 sampled through the day** (the health watcher already runs every
  five minutes and already calls `render_l`; it records each new seq's wall
  time into a bounded store), graded on the worst of the recent window, plus
  R1 for every runner. Broken alone: a second store, and the watcher's own
  emit is one of the overlapping builds it measures.

**The line it warns at.**

- **T1, past a third of the limit (40 s for CMD-006).** Reuses addendum 984's
  ruled rule for gate budgets, "each budget is THREE times its recorded
  measurement", read backwards: a measurement over a third of its limit has
  less than the ruled margin. Broken alone: the rule was ruled for release
  gate budgets, not for run-room limits; applying it here is an extension.
- **T2, past half the limit (60 s).** Chosen a priori. Broken alone: no source;
  a new number in a health decision path.
- **T3, only at the limit.** The row's own complaint: the first warning is the
  failure.

**What else could close the gap, broken.**

- **Raise CMD-006's limit.** Broken: widens a limit to pass a run, which
  addendum 984's rule forbids for gates ("A budget is never widened to pass
  one run"), and leaves the margin unwatched at the new number.
- **Make `build_l` faster.** Broken as a close: it answers today's number and
  watches nothing, so the next growth is unseen again. It is a cure, owed
  separately; the watch is what names it.
