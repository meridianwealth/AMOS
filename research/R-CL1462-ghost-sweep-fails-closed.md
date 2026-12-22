# R-CL1462 — the ghost sweep fails CLOSED on a read it could not make, and a kill is recorded only when read back

F346-GHOST-SWEEP-FAILS-OPEN / CL-1462. Session A10, worktree wt-A10, 2026-12-22. Fault row: vault
`05-build/open-items.md` CL-1462, logged by A6 2026-12-18, eng, needs_ruling no.

## Route (R4)

**The claim, with its FILE and QUOTE.** `scripts/daemon_manager.py` `_descendants` (base 9fe7f58b):

    try:
        out |= {c.pid for c in psutil.Process(pid).children(recursive=True)}
    except Exception:
        continue

`_ghosts`: *"(Proc, Identity) for each positively identified loop process that no live PID file owns"*, i.e.
`i.verdict == PI.LOOP and pr.pid not in managed`. `clear_unmanaged`: `_kill(pr.pid)`, then
`cleared.append(pr.pid)`, then `_record_kill(dict(row, action="killed"))`. `_kill` discards taskkill's return code.

1. **Our own cached data.** The live `data/daemon/ghost_kills.jsonl` (sha256 e04a015c9979, 82 rows, first row
   2026-10-14, last row 2026-12-17), read-only:
   - 77 rows are recorded "killed". Of the 38 that carry `pid_record` (CL-540's field), **26 are a loop's own
     child**: the record names a different pid, created under 1 s before the killed process, which is the
     F112 / CL-385 redirector pair.
   - **6 processes are recorded "killed" more than once, across 17 rows** (same pid, same create time). They
     are cross_asset 16012 (5 times), alerts 22980 (4), and regime 14352, creation 15780, venue_fees 57044 and
     probe_weekly 130616 (2 each). So at least 11 rows say a kill took when it did not.
2. **The failing thing's own docstring.** `_descendants` says that without the child read *"the child reads as
   a LOOP no PID file owns, a ghost, and `ensure` would kill every loop it had just started"*. Its own text
   names the consequence of the very read whose failure it swallows. `process_identity`'s rule is that
   UNRESOLVED is never a ghost. The sweep applies that rule to the command-line identity read, but not to the
   ownership read.
3. **Provenance and its scope.** CL-540 (addendum 1076) recorded the bursts and said *"the cause of the
   ghost-kill bursts is NOT established"*. Clause (c) applies: that sentence declares a missing measurement and
   bounds nothing. CL-540's added fields now locate the cause (step 1).

**The step that answered: 1**, our own store, together with the code read at 2.

## Differential (two or more candidate gaps, and the evidence that separates them)

- **H1. The tree read failed open.** `children()` raised and the child dropped out of the managed set.
- **H2. The liveness read dropped the redirector.** `_alive(record)` returned False, so neither the redirector
  nor its child was managed.
  - Separating evidence: under H2 the redirector itself is a LOOP candidate not in the managed set. The sweep
    records such a candidate as `skipped: "the pid record names this process"`. No such row exists on
    2026-12-14 (19 killed, 1 skipped "gone before the kill"). Two such rows do exist on 12-16, so H2 occurs, but
    it did not drive the 12-14 bursts.
  - **H2 is fail-safe as built.** Its skip already existed; the child is what dies. So H2 does not explain the
    kills, and the build covers both: ownership is read UP from the candidate, and a pid record names the
    ancestor whether or not `_alive` reads it.
- **H3. The kills were of real strays.** Against: every 12-14 row pairs the killed pid with a record pid created
  about 0.09 s earlier (creation: record 15740 at 1796945574.347, killed 15780 at 1796945574.436). That is the
  redirector and its child, not a stray.
- **H4. Re-killed processes were zombies** (exited, still listed). Measured against: on this machine an exited
  `python -c pass`, its Popen handle still held, is **not** listed by psutil, `PI.snapshot` returns None, and
  taskkill says "not found" (rc 128). So the processes recorded "killed" again 24 minutes or days later were
  live, and the kills did not take. WHY taskkill did not end them is not measured, because no return code was
  kept. The build keeps it.

## Gap (R3)

**What is missing:**
- A sweep that treats an ownership read it could not make as "not a ghost".
- A kill record that is written as "killed" only when the process is read back gone.

**What the system does today in their absence:**
- A failed tree read turns every release loop's interpreter child into a ghost, and the sweep kills it.
- Every kill is recorded "killed" and reported as cleared, whatever happened.

## Classification

- Not money, a venue order, the universe or compliance, and not a §51 or §46.3 amendment.
- No append-only file is rewritten: `ghost_kills.jsonl` gains fields and a new action value.
- No external send.
- **No new number in a decision path.** The read-back waits inside the 1.5 s reap wait that `clear_unmanaged`
  and `restart` already used, now named `REAP_WAIT_S`. The 2 s ownership tolerance is `_alive`'s existing one.
- eng, needs_ruling no, as logged. **The build proceeds.**

## Pre-mortem: "this fix failed in a month; why?"

1. **A genuine ghost survives while the reads fail.** That is the stated cost of failing closed. A stale
   loop holding old code and a log handle is no longer cleared during a snapshot outage. Bounded: it is cleared
   on the first sweep after the reads recover, and each skip is recorded with its reason.
2. **A pid record names a reused ancestor pid**, so a true ghost reads as owned. This is guarded twice: psutil's
   `parent()` refuses an ancestor newer than its child, and the ancestor's create time must match the record's
   within 2 s.
3. **Read-back after 1.5 s reads a slow exit as `kill_unconfirmed`.** That is honest ("unconfirmed", not
   "failed"). The process is not reported cleared, and the next sweep re-reads it. Nothing restarts on it: both
   callers of `clear_unmanaged` (`ensure`, and `main` for start and restart) only print `cleared`.
4. **The CIM fallback** (no psutil) reads a parent map without create times, so a reused parent pid reads as
   owned. That direction is fail-safe.
5. **The trigger is not fixed.** An 11.3 GB creation process and memory exhaustion remain. This build stops the
   sweep amplifying them; it does not stop them. CL-1321 (load) and the creation memory question own those.

## Research, graded (addendum 411; full text only, addendum 1833)

Every source was downloaded raw on 2026-12-22 and read in full. The files sit in the session scratchpad and are
not committed. They are cited by sha256 prefix.

| # | Source (full text) | Grade | Quote, verbatim | What it does not cover |
|---|---|---|---|---|
| R1 | psutil 7.2.2 source, `psutil/__init__.py` (sha256 7b6a0675824…) and `psutil/_pswindows.py` (0bbd52dcb21…), the installed copy | **B** (open source, no seller; the code is the primary record of what runs) | `children`: `ppid_map = _ppid_map()`; `_pswindows.Process.ppid`: `return ppid_map()[self.pid]`; `parent`: *"Return the parent process as a Process object pre-emptively checking whether PID has been reused"* | Says nothing on how often the snapshot fails |
| R2 | Microsoft Learn, "CreateToolhelp32Snapshot function", https://learn.microsoft.com/en-us/windows/win32/api/tlhelp32/nf-tlhelp32-createtoolhelp32snapshot (3510deb36e43) | **B** (Microsoft documents its own OS) | *"If the function fails with ERROR_BAD_LENGTH , retry the function until it succeeds."* | Names one transient failure. It does not say a low-memory snapshot fails, and that link is NOT established |
| R3 | Microsoft Learn, "taskkill", https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/taskkill (6794266737bb) | **B** (as R2) | *"/t Ends the specified process and any child processes started by it."*; *"/f Specifies that processes be forcefully ended."* | Gives no return-code contract, and no promise the process is gone when the command returns. Hence the read-back |
| R4 (other way) | systemd.kill(5), https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html (2fb15a2c5203) | **B/C** (a project describing its own design; no measurement) | *"If set to control-group , all remaining processes in the control group of this unit will be killed on unit stop"* | Linux cgroups. **It argues against walking the tree at all**: ownership is kernel membership, not a parent-pid read |
| R5 (other way, Windows) | Microsoft Learn, "Job Objects", https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects (3513c1ae8073) | **B** (as R2) | *"After a process is associated with a job, the association cannot be broken."*; *"if the job has the JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE flag specified, closing the last job object handle terminates all associated processes"* | Our loops' redirector already ends its child through a job (CL-385 §14). Asking the job for membership is not built here (LEFTOVER) |

The same grades, keyed by grade:

| Grade | Rows | Interest named |
|---|---|---|
| B | R1 | none sold; the psutil maintainers document their own library |
| B | R2, R3, R5 | Microsoft documents its own OS |
| B | R4 (B/C) | the systemd project describes its own design; no measurement |

No peer-reviewed source on supervisor ghost-sweeps was found or read, so **nothing is graded A**. The decision
rests on our own store (step 1) and on R1, the code that runs. R2 and R3 shape it, and R4 and R5 argue for a
different mechanism.

## Reconciliation (code, vault, research)

- **Code** (what runs): ownership is read DOWN from the record, its failure is swallowed, and the kill is
  unchecked.
- **Vault** (what was ruled): CL-211 made identity fail closed (UNRESOLVED is never a ghost). CL-540 made
  liveness fail closed (`UNREAD`: *"the read failed, which is not the process is gone"*). **The ownership read
  is the third read of the same decision, and it was never given the same rule.** That is an unbuilt intent,
  one of addendum 411's three causes: the rule exists twice and was not carried to the third read.
- **Research:** R1 shows children() and ppid() read the same system snapshot on Windows, so the build's
  upward read fails exactly when the tree read fails, and then refuses the kill. R4 and R5 say the robust
  answer is kernel membership. That is a larger change (the manager would need the job handle or a query of
  it), and it is recorded as a LEFTOVER, not built: the two fail-closed rules close the defect on the record.

## Own measurement (this tree and the live store)

Derived from data: the live `data/daemon/ghost_kills.jsonl` (e04a015c9979), read-only, as given at Route step 1.

Measured on this tree with psutil 7.2.2, py -3.14 (H4 probe): an exited child with its handle held is not
listed, `PI.snapshot` returns None, and taskkill returns rc 128 with *"ERROR: The process "73172" not found."*

## Plants and simulation leg

`tests/test_cl1462_ghost_sweep_fails_closed.py`, all on REAL processes in a temp tree with ROOT redirected, as
F69's tests do.

**Plants**, run on the base 9fe7f58b. All three are RED there:
- `test_plant_cl1462_a_failed_tree_read_kills_no_venv_launched_loop`: a loop launched through a real venv
  redirector. When `children()` raises, HEAD killed its child (`assert [16732] == []`). This is the 12-14
  incident reproduced.
- `test_plant_cl1462_an_unread_ancestry_is_never_a_ghost`: HEAD killed a process whose ancestry was unreadable.
- `test_plant_cl1462_a_kill_that_did_not_take_is_not_recorded_killed`: HEAD reported a no-op kill as cleared and
  recorded it "killed".

**Twins**, green on the base and with the build:
- `test_twin_cl1462_a_stray_is_still_cleared_when_the_tree_read_fails`: the sweep keeps its purpose.
- `test_twin_cl1462_a_kill_that_took_is_recorded_killed`.

**Simulation leg (planted run):** tests/test_cl1462_ghost_sweep_fails_closed.py

**Simulation leg, gates re-run.** No figure or threshold moves: the policy moves from fail-open to fail-closed. The existing
gates are re-run unchanged:
- F69's `scripts/mc_f69_ghost_identity.py`: I1-I4, identity, recheck and the live walker.
- CL-540's walker arm, through `tests/test_cl540_daemon_pages.py`: it kills no managed loop and still kills a
  stray, with its reads failing.

**Scenarios the research covers and this build does not:** kernel-membership ownership (R4 and R5).

## Break-test before adopting (drill step 14)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none apply. No model is fitted and
  no threshold is chosen. The plants are written from the store's own rows.
- **Cost differences:** a genuine ghost may live one sweep longer while the reads fail (pre-mortem 1). Each
  kill costs up to 1.5 s of read-back, inside the wait the sweep already took after any kill.
- **A settled ruling it re-opens:** none. It extends CL-211's and CL-540's own rules to the third read.
- **An existing module it duplicates:** none.
  - `process_identity.same_process` is reused, and still runs before every kill.
  - `nightly_task.end_descendants` ends the nightly's own tree and does not decide ownership.
- **A finding against the first draft, fixed:** NoSuchProcess raised inside `parents()` could have read as
  "gone" and let the kill proceed. It now reads as unread. Only NoSuchProcess on the candidate itself is
  "gone", and the recheck still decides.
- **Gate kept unedited:** CL-540's harness drives the sweep with fake pids. A gone candidate passes to the
  recheck rather than being called unread. That is the honest semantics, because there is nothing left to
  protect. It is not a change made for the check (R3): the gate is unchanged.

## What the mechanism does that the check does not require (R3)

- Every skip and every kill row now says which ownership read decided, and carries the tree-read exception,
  which on 12-14 was never kept.
- Every kill row carries taskkill's return code, what taskkill said, and the read-back. The next failed kill
  will show WHY, which the plants do not ask for.
- The CIM fallback no longer reads "could not read the list" as "the list is empty" (`_cim_python_read`), both
  for the kill read-back and for the parent map.

**Agreement:** our store, the code and the research agree:
- the store: 26 of 38 recorded kills were a loop's own child, and 17 rows re-"killed" 6 processes;
- the code: a swallowed `children()` failure, and an unchecked kill;
- the research: R1, the same snapshot under both reads; R3, taskkill promises no read-back.

So the two fail-closed rules close the defect on the record. **They disagree on the mechanism's ceiling:** R4
and R5 say ownership should come from kernel membership, not from a parent-pid read. That is not built
(LEFTOVER). And no source establishes that low memory makes the snapshot fail. That stays an inference: the new
`tree_read_failed` field will measure it at the next failure.

### Break test F346-GHOST-SWEEP-FAILS-OPEN#1
- attack the check's own claim :: `tests/test_cl1462_ghost_sweep_fails_closed.py` test_plant_cl1462_an_unread_ancestry_is_never_a_ghost raises in BOTH tree reads (children and parents), the case where "fails closed" could still kill; green at 28bb751c
- include files I did not write :: `tests/test_f69_ghost_identity.py` and `tests/test_cl540_daemon_pages.py` (F69's and CL-540's own tests of the walker), 34 collected, 34 passed with the build
- vary the world size :: `scripts/mc_f69_ghost_identity.py` re-run unchanged at seeds 7, 11 and fresh 20261222, 120 worlds each: GREEN, I1-I4 ok
- try the obvious fix and show it is wrong :: scripts/daemon_manager.py:1005 — the first draft read any NoSuchProcess from the ancestry as "gone"; psutil 7.2.2 `_pswindows.py` ppid() raises NoSuchProcess on a KeyError in the snapshot map, so a LIVE candidate could pass to the kill; split so only NoSuchProcess on the candidate itself is gone (commit 28bb751c)
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py select --paths scripts/daemon_manager.py tests/test_cl1462_ghost_sweep_fails_closed.py --run` — test-select-5, 7,530 collected, 7,528 passed, 2 skipped; live lane 73 collected, 72 passed, the one red passing 3 of 3 on re-run
- reproduce on the unchanged code first :: `tests/test_cl1462_ghost_sweep_fails_closed.py` on base 9fe7f58b: the three plants RED (a venv loop's child killed, `assert [16732] == []`)
- walk it on the AST, not on a string :: NOT PERFORMED — the build adds no string or pattern rule; identity is still process_identity's anchored rule, unchanged
