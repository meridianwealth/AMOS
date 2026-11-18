# R-CL726 — the health nightly hung, its orphan locked the log, and nothing paged (F120)

Session A6, 2026-11-16. Row CL-726 (vault `05-build/open-items.md`, logged by
amos-assistant through the door). Every measurement below was taken on this
machine on 2026-11-16 between 15:35Z and 16:10Z; every read of code names the
file and the commit it was read at.

## Route (R4)

**The claim, with its file and quote.** The row: *"The health nightly has not
completed since 2026-11-12 ... exiting 0x1 about a minute in on 11-14, 11-15
and 11-16, and nothing alarmed"*, and *"Cause of the 0x1 exits not located."*
The store `data/health/nightly_task/task_results.jsonl` (live tree) carries it:
`"last_run": "2026-11-13T02:30:01" ... "result": "TERMINATED AT THE LIMIT
(0x41306)"`, then three rows `"result": "non-zero result 0x1"`, each observed
at 02:31.

1. **Our own cached data** answered the cause. `data/health/runner.log` was last
   written 2026-11-12 04:00:06. `open(runner.log, 'ab')` from this session
   raises `PermissionError: [Errno 13]`; a new file in the same folder takes a
   cmd `>>` redirect (`REDIR_OK`); the file is not read-only (attributes
   `Archive`), its owner is `ADAPTIVE_APEX\info`, and it opens for reading.
   Restart Manager (`RmGetList`) names the holder: **PID 94400 python.exe,
   created 2026-11-13 02:30:01**, the start of the run the scheduler cut. Its
   parent cmd.exe no longer exists. PID 94400 has one child, PID 33780 (created
   2026-11-13 03:45:07), which has eight python children created in the same
   second: an xdist pool.
2. **The failing thing's own docstring** (`adaptive_apex/health/nightly_task.py`,
   head of file) already says it: *"the Python child finished because killing
   cmd.exe did not take it down."* CL-434 read this as harmless because the
   child finished. On 11-13 the child did not finish.
3. **Provenance and scope.** The scheduled task's action is
   `scripts\run_health_checker_nightly.cmd`, which runs
   `python.exe scripts\run_health_checker.py >> data\health\runner.log 2>&1`.
   cmd opens the redirect target before it starts python. While 94400 holds the
   inherited handle without write sharing, the redirect fails, python never
   starts, and cmd exits 1. That is the 0x1 one minute in, every night.
4. **Who consumes the value.** `task_results.jsonl` is written by the watcher
   (`nightly_task.watcher_record`, every five minutes) and read by the nightly's
   own `task_receipt` (`HC.nightly.task_result`, born in SHADOW) and nothing
   else: `grep task_results|nightly_task` over `adaptive_apex scripts tools`
   finds `detector_changes.py`, `nightly_task.py`, `run_health_checker.py` and
   `run_health_watcher.py`, and no alert rule. A nightly that cannot start
   therefore cannot report that it cannot start.
5. **The store of what happened.** The 11-13 run's last health store write was
   `data/health/milestone_scores.jsonl` at 02:34:26 (step 6w); no file under
   `data/` was written between 03:30 and 04:00; `data/governance/promotion_runs`
   has no 2026-11-13 log (the promotion line comes after the receipts).
   At the 11-13 HEAD (`9f41c6de`, the newest commit before 02:30 that day) the
   steps after 6w include 6za, `assignment_health.assignments_receipts`, which
   calls `handoff_check.verify(..., run_tests=True)` and, through it,
   `handoff_check.run_pytest(..., workers=CLOSE_WORKERS)`; `CLOSE_WORKERS = 8`
   (`handoff_check.py:227`) and `run_pytest` is `subprocess.run([... "-m",
   "pytest", ... "-n", "8", "--dist", "worksteal" ...], capture_output=True)`
   with **no timeout** (`handoff_check.py:328`, same at HEAD `ce54d3cf`).
   A hanging test is on record: commit `bd42c7ad` says
   *"tests/test_cl611_rerun.py hangs at HEAD and at older commits too, in
   durable_replace.open_shared"*.
6. **The ledger**: CL-434 (addendum 954) ruled the limit (A, PT3H, Hussain's
   act) and the result reader (C). No disposition covers a hung run or an
   alert on the recorded result.

The step that answered: **1** (our own data), confirmed by 2 and 5.
Clause (b) holds for the hang's *test*: nothing on record names which test
hung on 11-13, because `capture_output` keeps the `-v` lines in the hung
process's pipe; the suspect above is a suspect, not a finding.

## Differential

- **G1 — the redirect target is locked by a survivor of the cut run** (chosen).
  Separating evidence: the Errno 13 on append with read access intact and no
  read-only bit; Restart Manager names a python created at the cut run's start;
  runner.log unwritten since 11-12, which is exactly what a run that never
  started produces (python's own traceback would be in runner.log).
- **G2 — python starts and fails at import** (the row's open question).
  Refuted: an import failure prints a traceback through `2>&1` into runner.log,
  which has not been written since 11-12; live-review's note says imports load.
- **G3 — the interpreter path moved** (the 2026-09-08 Q32 class).
  Refuted: `pythoncore-3.14-64\python.exe` exists, 3.14.3.
- **G4 — ACL or S4U token refuses the file.** Refuted for the folder (a new file
  writes) and by the ACL (`Authenticated Users:(M)`); the denial is a sharing
  violation from an open handle, which Restart Manager confirms.
- **G5 — the 11-13 cut was slowness, not a hang.** Refuted: the run was 75
  minutes in when the eight-worker pool started, and the pool is still alive
  three days later.

## Gap (R3)

Three missing mechanisms, one chain:

1. **The nightly has no bound of its own.** A suite it runs (6za's re-verify)
   can hang it forever, and the scheduler's limit is the only stop. That stop
   kills cmd.exe only, so python and its pool survive. Today, in its absence, the
   run never ends, keeps runner.log open, and every later night dies at cmd's
   redirect.
2. **Nothing alarms on the task's recorded result.** The watcher records it
   faithfully; only the next nightly reads it, so a nightly that cannot run cannot
   report itself. Today, in its absence, four nights failed with no page. This is
   F120's own mechanism (nothing reads the task's result) recurring one level up.
3. **A bare timeout would not close gap 1** (measured, below): on Windows
   `subprocess.run(timeout=)` kills the direct child and leaves its children
   alive, so a bounded call that only times out would leave the same orphan pool.

What the mechanism does that the check does not require: the bound ends the
**whole tree** (not just the call), at the task's **own limit read from the
scheduler** (not a constant), and says in runner.log which step and which
arm it ended in. The page fires from the watcher's record, **independent of
whether the nightly ran at all**.

## Classification

Health harness only: no money, no venue order, no universe or compliance act, no
§51/§46.3 amendment, no append-only rewrite, no external send. **No new number**:
the bound is the task's own `ExecutionTimeLimit` (PT3H, Hussain's act under
CL-434 (A)), read live; the page's run length is `STATION_FAILING_N = 3`, the
ruled R-F97-1 run (alerts/rules.py, "N = 3 is HC.repeat_failure's run-of-3,
borrowed"), borrowed again. **One PROVISIONAL**: whether a nightly, which runs once
a day, should page on the first failed night (N = 1) rather than the station's
three. The default stays at the ruled 3, and the provisional goes to amos-assistant.
**One operational act is not mine**: stopping PID 94400 and its tree. It was sent to
amos-assistant at 2026-11-16 ~15:50Z; nothing was killed by this session.

## Pre-mortem

Assume in a month this failed. Why?

- The watchdog thread never runs because the main thread holds the GIL in C.
  Countered: the hang is `subprocess.run` waiting on a pipe, which releases the
  GIL; the plant hangs exactly that way.
- The watchdog kills the tree but the scheduler cut cmd first and the
  surviving python is the watchdog's own process: fine, it is python that exits.
- The limit is read when the scheduler is unreadable (`TaskUnreadable`): the
  nightly then runs unbounded as today. Stated as a limit; the page still fires.
- The page never fires because the watcher is itself dead: the watcher's own
  liveness is a separate standing-loop question (`alerts/rules.py` loop
  liveness); stated as a limit, not solved here.
- N = 3 nights is too slow (three days of no health readings): the provisional.
- A legitimately long heavy-tier Sunday run is ended at the limit: that is what
  the scheduler already does; the watchdog only makes the ending clean and
  recorded.

## Research (graded)

| # | Source | Grade | What it says, and what it bears on |
|---|---|---|---|
| 1 | Python docs, `subprocess.run` / `Popen.communicate`: "If the timeout expires, the child process will be killed and waited for." | B (python.org, project documentation; sells nothing, self-published) | Kills *the child*. Silent on grandchildren, which is the gap. |
| 2 | Microsoft docs, `TerminateProcess` and Task Scheduler "Stop the task if it runs longer than" | B (Microsoft, documenting its own product, Windows) | Terminating a process does not terminate its children; the task's action process is the one stopped. |
| 3 | Microsoft docs, Job Objects, `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` | B (Microsoft, Windows) | The OS's own tree-ending mechanism. It helps only if the killed process owns the job; here the killed process is cmd.exe, which we do not control. |
| 4 | **The other way:** pytest-timeout (README, the plugin's maintainers) argues for bounding *each test* in-process (signal or thread method) rather than killing from outside | B (open-source maintainers, self-published; sells nothing) | A per-test bound would name the hung test. It is not installed in this estate, and adding a dependency to a release is an environment act (`governance/environment.py`). Recorded as the better *diagnostic*, not adopted. |
| 5 | Own measurement, below (E-1) | D | The grandchild survives a `subprocess.run` timeout on this machine. |

Sources 1–4 are cited from their documentation as recalled, not re-fetched
this session; the one claim they are used for (children survive a parent's
kill) is the one measured directly in E-1. Decide on that measurement, let 2–4
shape.

## Reconciliation

- **Code vs vault.** The code (`nightly_task.py`) records the result and grades
  it in SHADOW. The vault's row says *"nothing alarmed"*. They agree; the reason
  is an unbuilt intent: CL-434 built the reader and left the alarm to the
  nightly's own receipt, which presumes the nightly runs.
- **Code vs research.** CL-434's docstring treated the surviving child as benign
  (*"the Python child finished"*). The research and E-1 say the survivor is
  the general case on Windows. The assumption held only while every run
  finished. That is the overturned assumption, here overturned by our own
  store.
- **Vault vs research.** The row names the gap as the alarm only. The research adds
  the bound and its tree-kill. The row's own text, *"F120's own mechanism ...
  recurs one level up"*, already points at both.

## Measured on this tree

- E-1 (`scratchpad gc_probe.py`, reproduced in the plant): a parent runs
  `subprocess.run([python, -c, <spawns a sleeping grandchild>], timeout=4)`;
  after `TimeoutExpired` the grandchild's exit code is STILL_ACTIVE (259),
  i.e. **ALIVE**. Measured 2026-11-16.
- E-2: the holder lookup above (Restart Manager, PID 94400), and the process
  tree 94400 → 33780 → eight workers, read with `Get-CimInstance Win32_Process`.
- E-3: nightly durations from `task_results.jsonl` (observed-at minus start,
  an upper bound): 11-09 ≤ 71 min, 11-10 ≤ 116 min, 11-11 ≤ 36 min,
  11-12 ≤ 91 min; all inside PT3H, so ending at the limit cuts no healthy
  night of the last week (derived from data, the store named).

## Simulation

No figure, threshold or policy moves: the bound is the scheduler's own limit,
and the alert's run length is the ruled N = 3, borrowed. A replay stands in for
the Monte Carlo: the new rule, replayed over the live `task_results.jsonl`, fires
first on the row of 2026-11-15 (the third non-zero night in a row) and on no
earlier row. N = 1 would have fired on 2026-11-13. Both are stated for the
provisional.

## Break test (before adopting)

- reused holdout, hindsight labels, small N per cell, uncounted trials: no
  model is fitted; n/a.
- cost differences: none.
- a settled ruling it re-opens: CL-434 (A) and (C). It re-opens neither: the limit
  stays Hussain's PT3H and is read, not set; (C)'s receipt is unchanged; the
  page is a new reader of (C)'s record. R-F97-1's N = 3 is borrowed, not
  altered.
- an existing module it duplicates: tree-kill is the estate's
  `taskkill /PID n /T /F` idiom (`scripts/daemon_manager.py:_kill`,
  `release_gates.py:361`, `runtime/kill_trial.py`); the alert is the
  `tester_station_failing` pattern. Both reused, no new module.

**Agreement:** code, vault and research agree that the recorded result had no
alarm and that a cut run's child survives. They DISAGREE on whether the survivor
is benign. CL-434's docstring says the child finished; E-1 and the live tree
94400 → 33780 say a hung child holds its handles indefinitely. The build stands
on the measurement.

## Limits

- The test that hung on 11-13 is not identified (clause (b): a suspect is not a
  finding). The bound names the step and arm it ended in from then on.
- A run the scheduler cannot read (`TaskUnreadable`) stays unbounded.
- The watcher's own death is not this row's; if it dies, no row is recorded and
  this page cannot fire.
- The close queue shows `F98-20261113T162852Z-101 RUNNING` since 2026-11-13,
  started the same afternoon. It is the same `run_pytest` with no bound, outside
  the nightly, so it is outside this row; amos-assistant is told in the hand-off
  as a possible peer row.

## Dated note, 2026-11-16, same session: A9's per-test deadline landed while this was built

`4016f166` (F140 / CL-720, session A9) added `governance/test_deadline.py`: every
test run through `handoff_check.run_pytest` arms `faulthandler.dump_traceback_later(3600 s,
exit=True)`, so a test that never returns is NAMED and ends its own worker. The
nightly's step 6za goes through the same `run_pytest`, so this is research
source 4's in-process bound, now built. It does not duplicate this build, and the
reasons are checked against its own docstring:

- it bounds ONE TEST at 3,600 s. The nightly's bound is the task's PT3H for the
  WHOLE run. Two hung tests in 6za, or one plus a slow heavy Sunday, still reach the
  scheduler's limit, and the scheduler still kills cmd.exe only, leaving the
  same survivor. `arm_bound` is the backstop that ends the tree and exits.
- it says nothing when the nightly cannot START (the 0x1 nights). The page reads
  the watcher's record and fires either way.
- its naming of the hung test closes this note's clause (b) limit for future
  hangs; the 11-13 test stays unidentified.

**Agreement (amended):** the two bounds are complementary layers. The test-level one
names the culprit, and the run-level one guarantees that no survivor outlives the night.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| B | Python docs, `subprocess.run` / `Popen.communicate`: "If the timeout expires, the child process will be killed and waited for." (line 146) |
| B | Microsoft docs, `TerminateProcess` and Task Scheduler "Stop the task if it runs longer than" (line 147) |
| B | Microsoft docs, Job Objects, `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` (line 148) |
| B | **The other way:** pytest-timeout (README, the plugin's maintainers) argues for bounding *each test* in-process (signal or thread method) rather than killing from outside (line 149) |
