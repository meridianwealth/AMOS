# R-CL1078 — a process this session may not open reads as GONE (route, differential, gap, build)

F118 / CL-1078, session A7, worktree wt-A7, 2026-12-04. The row was logged by A9 (F257) from a gate-slot
wait line that called a live holder "(PID gone)". Built on a3a080b5.

## Route (R4, in order)

The claim, with its file and quote: `adaptive_apex/governance/promotion.py` `_pid_alive` (a3a080b5):
*"h = k.OpenProcess(0x1000, False, int(pid)) ... if not h: return False"*. Every failed open reads
"not running", whatever the reason it failed.

1. **Our own cached data.** A9's measurement (the row): the wait line printed *"slot-0 pid 54228
   scripts/mc_f21_commit_route.py since 2026-12-04T15:59:15Z (PID gone)"* while `Get-Process -Id 54228`
   listed a live python.exe. Re-measured here (below): 200 of 694 live pids refuse OpenProcess with error
   5, every one read as dead. The step answers: the defect claim SURVIVES.
2. **The failing thing's own docstring.** `lost_attempt`: *"The pid test is the one `running_attempt`
   uses, with its limit: a reused pid reads as running (LWN 794707)."* The only limit it declares is
   pid reuse. A refused open is not declared, so clause (b) applies: silence is not an explanation.
3. **The provenance and its scope.** `_pid_alive` was written for a single-user, single-rights estate. The
   S4U scheduled tasks run elevated (CL-1049), which leaves the documented scope. This is a contradiction
   between the function's scope and the estate it now runs in: clause (a), the finding.
4. **Who consumes it.** `promotion.running_attempt` (the lock's "is it running?"), `promotion.lost_attempt`
   (records LOST), `attempt_lock.__enter__` (on not-running: record LOST, REMOVE the marker, take the
   lock), `health/release_promotion.should_attempt` (starts an attempt), `gate_slots.holders` and
   `wait_line` (STALE, "(PID gone)"), `health/ruled_behaviour.running_rerun`, `tools/hooks/close_rearm`
   and `tools/hooks/notice_wait` (`still_wanted`). Every consumer reads "dead" as licence to reap, record
   or replace, and reads "running" only as a reason to wait.
5. **The store.** A9's wait line (above). No LOST row was read wrongly on the chain today; the exposure is
   the lock, which a non-elevated reader would break under an elevated holder.
6. **The ledger.** No disposition for a refused open. CL-1049 records the elevated S4U tasks.

The step that answered: 1 (measured), held by 2 (b) and 3 (a).

## Differential (at least two candidate gaps, and what separates them)

- **G1, the reading:** `_pid_alive` folds "no such process" and "may not open" into one False.
  Separated by the error code: a pid that names no process fails with 87 (ERROR_INVALID_PARAMETER), a live
  one this process may not open fails with 5 (ERROR_ACCESS_DENIED). Measured: both, below.
- **G2, the holder really is dead and Get-Process was wrong:** separated by psutil, which reads the
  refused pid's creation time from the system process list. pid 3192 (lsass) is refused by OpenProcess
  and psutil reads `create_time` 1796229411.13. A refused pid is a live one.
- **G3, pid reuse (the documented limit):** a live pid may be a *different* process from the record's
  writer. This is real, but it errs the other way (dead read as alive). It is not the reported fault. It
  matters for the cure: reading a refused open as alive would also read a REUSED refused pid as alive,
  and that would wedge the lock.

**Agreement:** the code (the `if not h: return False` branch), the store (A9's "(PID gone)" of a live
python.exe) and our own measurement (200 refused live pids, every one read dead; a nonexistent pid fails
87) agree on G1. G2 is ruled out by psutil's creation time. G3 is real, and it errs the opposite way, so
the cure has to carry it.

## Gap (R3)

**Missing:** a liveness reading that tells "cannot open" apart from "gone", and a way to tell "the writer"
apart from "a process now holding its pid". **Today, without it:** a promotion attempt, gate-slot holder
or re-run held by a process this session may not open reads as dead. A non-elevated `attempt_lock` would
record a running attempt LOST, remove its marker and start a second attempt beside it. The wait line
sends a builder chasing slot holders that are alive.

**What the mechanism does that the check does not require:** it takes the writer's record time
(`written_at`, the record file's mtime) and reads a pid created after it as gone. That closes, wherever a
record time is known, the reuse limit `lost_attempt` declares. And it fixes the same fold on POSIX, where
`os.kill(pid, 0)` raising PermissionError (EPERM) means the process exists.

## Classification

Engineering, inside the delegation interval: no money, venue order, universe or compliance; no §51 or
§46.3 amendment; no append-only rewrite; no external send. One new number, `_CREATED_SLACK_S = 2.0`. It is
not in a trading decision path: it is the clock slack of a process-identity test, chosen a priori as the
2 s the estate's other create-time readers already use (`research/loop_record.process_alive`,
`scripts/daemon_manager._alive`). No ruling is owed.

## Pre-mortem

Assume the fix failed in a month. Why?
- **A dead holder's pid reused by an elevated service wedges the lock** (refused, therefore read alive).
  Covered where `written_at` is passed (running_attempt, lost_attempt, gate_slots): psutil reads the
  creation time of a refused process, and a newer process reads gone. NOT covered for `running_rerun`,
  `close_rearm` or `notice_wait`, which pass a pid only. They wedge no shared lock: they wait, and a
  reused pid was already read alive by the old code when it could be opened. Recorded as a leftover.
- **psutil is missing in a release environment.** `_created_at` then returns None and the reading falls
  back to "running". That is the conservative direction, and it is the old documented limit, not a new
  one. psutil is pinned in `requirements.txt`.
- **A refusal other than 5 or 87** (e.g. a transient error) now reads alive, where it read dead before.
  Conservative for every consumer (wait, do not reap).
- **The marker's mtime moves after the write** (copied, touched). Then a live writer would read created
  BEFORE it, which is still alive. Only a time EARLIER than the creation reads gone. A copy with a
  preserved older mtime could read a live writer as gone, but no tool copies the marker.

## Research (graded)

| Grade | Source | What it says | Scope | Used for |
|---|---|---|---|---|
| B | Microsoft, `OpenProcess` and *System Error Codes* (Win32 API reference; Microsoft sells Windows and documents its own API; not re-read this session) | a failed OpenProcess sets the last error; 5 = ERROR_ACCESS_DENIED, 87 = ERROR_INVALID_PARAMETER | Windows only | the two codes the fix keys on; replicated by our own measurement below (D) |
| A | The Open Group, POSIX `kill()` (the standard; not re-read this session) | `kill(pid, 0)` checks existence; EPERM means the process exists but the caller may not signal it; ESRCH means none | POSIX | the same fold fixed on POSIX: PermissionError reads alive |
| B | psutil 7.2.2, `pid_exists` / `Process.create_time` (open-source library; sells nothing; measured, not read) | reads a refused pid as existing and reads its creation time (pid 3192 lsass, refused by OpenProcess, `create_time` 1796229411.13) | Windows and POSIX | `_created_at`, the reuse check for a refused pid |
| B (argues the other way) | LWN 794707, pidfd (LWN sells subscriptions; already cited in `lost_attempt`) | a pid names a process only while it lives; a reaped pid is recycled, so "the pid exists" is not "it is my process" | every OS with recycled pids | why reading refused as alive needs the `written_at` check, or a reused refused pid would wedge the lock |

Decision rests on our measurement (D), which replicates both documented codes. The contrary source shapes
the reuse check.

## Reconciliation

The code (what runs) reads a refused open as dead. The vault (what was ruled) says nothing about
refusal; CL-1049 records the elevated tasks. The research (what is known) says a refusal names a live
process. Why they disagree: an **unbuilt intent**. The function predates the elevated S4U tasks, and its
docstring names only pid reuse. No settled ruling is re-opened.

## Own measurement (measured on this tree, 2026-12-04, read-only)

Derived from data: `tasklist` over every live pid, each opened with PROCESS_QUERY_LIMITED_INFORMATION,
then `promotion._pid_alive` read. Script: the session scratchpad's repro1078.py (its code is in the test
file's live plant).

- At a3a080b5: 694 live pids. 460 opened (all read alive). **200 refused with 5, all read DEAD** (34
  python.exe, 84 svchost.exe, 18 conhost.exe, System, lsass, ...). 34 failed with 87: short-lived
  git/bash/tasklist processes that had exited between the listing and the open. Nonexistent pids 999996
  and 3999999996 both fail 87.
- After the fix: 199 refused, **all read alive**. 11 read dead, every one failing 87: exited between the
  listing and the open. One opened with an exit code other than STILL_ACTIVE, i.e. exited.

## Simulation leg

**Simulation leg (planted run):** tests/test_cl1078_refused_open_is_alive.py

A Monte Carlo is not owed: no trading figure, threshold or policy moves (drill step 13 applies "where a
figure, threshold or policy moves"). The one new constant is a clock slack chosen a priori (above). The
plants are: a refused open (injected), a real refused live pid on this machine, the lock under a refused
holder, the wait line, and a reused pid newer than the record. Each is RED on a3a080b5. The twins are own
pid, nonexistent pid, a dead marker still LOST, and an own holder HELD, all GREEN before and after.

## Break-test (step 14)

- reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable (no fitted figure).
- cost differences: none. One psutil call happens only when a record time is passed.
- a settled ruling it re-opens: none (CL-953's LOST reading is kept: a pid that is truly gone is still
  LOST, by the twin).
- an existing module it duplicates: `research/loop_record.process_alive` and `daemon_manager._alive` are
  record-shaped, psutil-only and three-valued. They are not drop-in for a bare pid with "unknown reads
  running". `build_progress.pid_alive` shells out to tasklist (10 s timeout). The fix stays in the one
  primitive four consumers already import, and uses psutil the way those two modules do.

## Build and proof

`adaptive_apex/governance/promotion.py`: `_open_state` (the OpenProcess answer with its error code),
`_created_at` (psutil), `_pid_alive(pid, *, written_at=None)` (only 87, or an exit code, reads gone;
EPERM on POSIX reads alive; a creation time after `written_at` + 2 s reads gone), and `_written_at`.
`running_attempt` and `lost_attempt` pass the marker's mtime. `adaptive_apex/governance/gate_slots.py`:
`_pid_alive` and `holders` pass the holder record's mtime.

LEFTOVER: `health/ruled_behaviour.running_rerun`, `tools/hooks/close_rearm` and `tools/hooks/notice_wait`
now get the refused-open fix, but they pass no record time, so their reuse limit stands as before.
