# R-CL1570-1571: how record_ruling writes the register's working copy

Session A12, worktree wt-A12, F35-SITTING-RULING-ROUTE, 2026-12-23. Two rows, both
logged through the door by A12 (door lines 7e397d52, vault rows f2d0c110), both
`eng`, ruling `no`. The work came from the 03:17Z loss of the CL-1567 row and from
amos-assistant's report of three stray ruled cells. amos-assistant stopped
`record_ruling` at 29 of 59 rows until this landed.

## Route

Claim 1 (CL-1570): `adaptive_apex/governance/ruling_record.py` `write_working_copy`
reads the register (`with open(path, "rb") as fh: now = fh.read()...`), builds the
cells, proves them, and then calls `replace(tmp, path)`. It holds no lock and does
not compare the bytes again before the replace.
Claim 2 (CL-1571): `commit` calls `write_working_copy(vault, p)` and only then
`if head_now != p.head: raise RulingRefused(... "re-plan")`.
Step 2 answered it: the function's own docstring says it writes "onto the working
copy AS IT IS NOW (a peer may have written since the plan)". So the writer knows
about peers, but it guards only against peers who wrote before its own read.
Step 4 (consumers): the door (`tools/log_fault.py`), `tools/register_order.py`
`write_column` and `tools/residual_backlog.py` write the same file. All three take
`fault_intake.door_lock`, and register_order also re-reads the bytes before it
writes. Step 5 (the store of what happened): the vault working copy lost the
CL-1567 row at 03:17:11Z, and the cells of CL-100, CL-894 and CL-1154 were left
uncommitted until vault 07e9d0ff. Under clause (a), the two owners disagree, and
that disagreement is the finding: four writers share one file, and three of them
take the lock.

## Differential

1. **The route's merge-forward erased the row.** After a blob landing,
   `commit_guard.sync_worktree` rewrites the shared working copy too. Against this:
   `_sync_once` compares the bytes before its rename ("the file changed during the
   merge" gives RACED and a redo, commit_guard.py `_sync_once`). A door write in its
   window is redone onto, not erased. Only the gap between that compare and the
   rename is left.
2. **record_ruling's own write erased the row (the chosen reading).** It has no
   compare, and its read-to-replace window is about 2.5 s (Measurement). A door
   `--write` in that window is overwritten whole.
3. **CL-1571 is CL-1570 again.** It is not. CL-1571 needs no second writer at
   all: a single refused commit leaves the cells on its own. They are two
   mechanisms that share one function, so they are two rows and one build.

## Gap

What is missing: (1) one serialisation of every writer of the register's working
copy, plus a check before the replace for a writer that skips it; (2) a refused
ruling write that leaves nothing behind. What the system does without them: (1) a
door row landed during a ruling write disappears from the working copy, and nobody
is told; (2) a refusal leaves ruled cells in the working copy that HEAD does not
carry, and someone has to find them and commit them by hand.

## Classification

None of the stop kinds apply: no money, no venue, no universe, no compliance, no
amendment, no external send. There is no new number in a decision path.
`WC_REBUILDS = 3` bounds a retry in a governance writer, is chosen a priori with
its reasoning beside it, and decides nothing about trading.

## Pre-mortem

Assume this fix failed a month from now. Why?
(a) **A held lock stalls the door.** The lock is now held across a vault landing.
The landing ran in seconds in the tests (estate guards off for the vault). The
door waits up to 60 s and then refuses by name ("no fault-log door lock"). It
never writes unlocked.
(b) **A deadlock.** Nothing inside `SC.plan` or `SC.land` takes `door_lock`
(grep: only fault_intake, log_fault, register_order and residual_backlog do), so
the non-reentrant lock is never taken twice.
(c) **The restore erases a peer's row.** The restore only puts back bytes this
write wrote: the whole file if it is still exactly what was written, otherwise
only the named row lines that are still this write's lines. Plant
`test_cl1571_a_refusal_after_an_outside_write_restores_only_the_named_row`.
(d) **A writer outside the lock is still raced.** Obsidian, git, or a peer's
merge-forward can still move the file between the compare and the replace. That
window is two reads and a rename, not 2.5 s. It is stated, not closed (see Residual).
(e) **The first form of the fix.** That form was "commit first, working copy after",
and the commit route REFUSED it: "the blob drops 1 line(s) that HEAD AND the
working tree both carry". The route's own guard requires the working copy to carry
the change before the landing. That is why the shipped form writes the working
copy first, inside the lock, and restores it on a refusal.

## Research

| Grade | Source | What it says, scope | Used |
|---|---|---|---|
| A | The Open Group Base Specifications, `write()`, and the Microsoft C runtime `_open` / `_O_APPEND` docs, as graded and quoted in `adaptive_apex/governance/locked_append.py`'s docstring (I53 / CL-100) | no atomicity promise for concurrent writers of a regular file beyond the append offset; serialisation has to come from a lock every writer takes | yes: the reason for a shared lock rather than trusting a fast replace |
| B (D on this machine) | `scripts/mc_two_log_register.py` attack A1 (the estate's own measurement, cited by locked_append) | four unserialised writers to one file lost up to ~400 of 1,600 rows; one writer per file lost none | yes: concurrent unlocked writers lose rows here, measured |
| contrary | the "small writes are atomic in practice" claim (C, practitioner folklore, recorded as refuted by A1 in locked_append) | argues no lock is needed when the write is fast | weighed and rejected: the write here is not small (4.3 MB) and its window is 2.5 s |
| — | external literature on optimistic concurrency (compare-and-swap, lost update) | not read in full this session | NOT USED (addendum 1833: no leaning on abstracts or recollection) |

## Reconciliation

Code: three writers take `door_lock`, and `ruling_record` takes none. The route's
merge-forward compares bytes before it renames. Vault: the door's comment
(fault_intake.py, `DOOR_LOCK_REL`) says the lock "serialises door against door; a
writer that skips the door is caught by the mtime guard". That covers the door's
own write, not a second writer that overwrites after the door has finished. That
is an unbuilt intent: the door assumed the register's other writers were in its
lock. Research: a lock serialises only the writers that take it, so the writers
that do not take it need a compare. That is what register_order and the
merge-forward already do. All three legs agree once the cause is named: the lock
existed, and one writer was never put inside it.

## Measurement

Measured on this tree (`research/cl_f35_wc/measure_wc_window.py`, output beside
it): on vault HEAD's register (4,289,398 bytes, 1,566 rows), the read-to-replace
window of `write_working_copy` is 2.526 s median over 7 runs (2.470 to 2.576). The
store is the vault register at HEAD 0fcc2204. amos-assistant's 29 landings in
sequence each opened that window. Plants on HEAD 7e397d52:
`research/cl_f35_wc/plants_on_head_7e397d52.txt` (5 RED with the planted reasons,
2 twins green). Built: `research/cl_f35_wc/plants_built.txt` (7/7), and the
restore-branch plant added after (1/1).

## Simulation

**Simulation leg (planted run):** tests/test_cl1570_1571_ruling_record_wc.py

No figure, threshold or policy in a decision path moves. The leg is the planted
run: a door row written inside the window, a door holding its lock, a writer that
never settles, a moved HEAD, a route refusal, and a route refusal after an outside
write. Each one is RED on HEAD and green when built. The twins are green on both.

## Residual

A writer that skips the door's lock (an editor save, a git checkout, a peer's
merge-forward) can still land between the compare and the replace. That window is
two reads and a rename, the same one `commit_guard._sync_once` carries. It is not
logged as a new row, because the merge-forward's own unlocked compare-and-rename is
the same exposure and is that module's to close. Residual: none.

**Agreement:** the route, the measured 2.5 s window and the door's own comment
agree that the register had one lock and one writer outside it. The leg that
disagreed was the commit route: it refused the commit-first form of the CL-1571 fix,
and that refusal is why the shipped form writes and then restores inside one hold
of the lock.

## Follow-up, 2026-12-23 18:50Z (session A12): HC-39d red, the lock moved to its own owner

**Route.** The defect claim: `tests/test_fault_intake.py::test_nothing_unattended_can_call_the_door`
is RED since a1d0339e3. FILE `adaptive_apex/governance/ruling_record.py`, QUOTE (line 1417 at
b676cc8e): `from adaptive_apex.governance import fault_intake as FI`. Step 2 answered: the
test's own docstring, "nothing under `adaptive_apex/` and no loop or runner in `scripts/`
imports it". A15's focused run at e78ccc08 recorded the same red as PEER on this build.

**Differential.** (a) The test is too broad: a module that only takes the door's lock is not
an emitter, so the check should allow it. (b) The lock is in the wrong module: the lock is
shared infrastructure that four writers take, and it lived inside the door, so reaching it
meant importing the door's row writers too. (b) is the reading built. It needs no change to
the check (R3: nothing about the check changes in the same act as a build). It also takes the
door's writers out of ruling_record's reach, which (a) would not.

**Gap.** The lock has no owner of its own. Today any writer that must serialise with the door
imports the whole door, and HC-39d cannot tell that writer from an emitter.

**Classification.** Engineering only. No money, venue, universe, compliance, amendment,
append-only rewrite, external send or new number. No ruling.

**Pre-mortem.** If this fix has failed in a month, the likely cause is a split lock: the move
leaves two DOOR_LOCK names (`fault_intake.DOOR_LOCK` and `door_lock.DOOR_LOCK`), and a test or
caller that patches only one gets a second lock file, which brings CL-1567's lost row back. It
is guarded twice. First, fault_intake re-exports the owner's objects by name
(`FI.door_lock is DL.door_lock`). Second, a twin test shows that the door holding the lock
blocks ruling_record's default lock. The world fixture patches both names. Remaining
exposure: `door_lock(path=DOOR_LOCK)` binds its default when the module is defined. Every
caller in tools/ and scripts/ passes the path explicitly (grep at b676cc8e: log_fault,
register_order, residual_backlog, mc_fault_intake), and ruling_record reads the owner's name
when it is called.

**Measurement.** Plant on HEAD b676cc8e bytes (`git show`, no checkout):
research/cl1570_hc39d/plant_on_head.txt names the import. The built tree is in
research/cl1570_hc39d/focused.txt.

**Simulation leg:** none. No figure, threshold or policy moves; the planted run is the leg
(tests/test_f35_door_lock_owner.py: plant RED on HEAD, twins green).

**Break test (seven items).** Reused holdout, hindsight labels, small N, uncounted trials and
cost differences do not apply: no statistic. Settled ruling re-opened: none, because
CL-1570's lock and hold are unchanged. Existing module duplicated: none. The primitive moved;
it was not copied (fault_intake's copy is deleted and re-exported).
`append_census.DECLARED_SITES` follows the move.

**Agreement:** the test's docstring, A15's PEER attribution and the AST read of HEAD agree on
the one import. Nothing disagreed. Residual: none.
