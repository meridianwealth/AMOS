# R-CL1555 — the phase ledger's nightly job, scheduled (F08 / CL-1555)

Session A9, worktree wt-A9, 2026-12-22. F08-HUNT-BY-SHAPE, row CL-1555 (logged by this session at 64b31a46,
vault 99a354f2), the residue of R-CL77-2 W1b (f8b6a69e, ledger addendum 1890). An eng row: no ruling is
asked. The build stands under R-CL77-2's PROVISIONAL claim, since its job is part of W1b's design.

## Route

The claim, with its file and quote: `research/R-CL77-2-hunt-wiring-four-steps.md` section 3 (W1b) reads
*"a nightly job of its own continues each snapshot toward the cap under a CPU budget it reports"*. But
`scripts/run_phase_ledger.py`'s docstring is a one-shot (*"`--on` is required"*), and
`scripts/daemon_manager.py` `LOOPS` has no entry that runs it. Here is each R4 step in order:

1. Our own data. Measured on this tree, 2026-12-22: `grep -n run_phase_ledger scripts/daemon_manager.py`
   finds nothing, and neither does `grep -rn run_phase_ledger scripts/*.cmd`. The live tree's
   `data/loop_state/` has no `phase_*` store yet, because the current release r20261207-0ba5bb7
   (`tools/release.py status`) predates f8b6a69e. Neither the sweep's snapshots nor the job runs live
   until a later adopt.
2. The thing's own docstring. `phase_ledger.py` says *"`continue_pending` — the nightly job's work"*.
   The job is declared nightly and built one-shot.
3. Provenance and scope. R-CL77-2 W1b is PROVISIONAL (addendum 1890). Its nightly cadence is part of the
   design that was asked, so it is not a new number here.
4. Who consumes it. Nobody reads `phase_end_control.jsonl` to decide anything (record-only). The record's
   consumer is the later ruling on whether BHY should gate.
5. The store that records what happened. There is none yet. That absence is the defect.
6. The ledger. Addendum 1890 states *"The job is scheduled nowhere: logged as CL-1555"*.

Step 1 answered. The claim SURVIVES: the job is built and called by nothing.

## Differential

* **G1 (the row as logged): no schedule.** Nothing starts the job, so snapshots are never continued and no
  boundary is closed unless someone runs it by hand. Evidence: step 1's grep.
* **G2 (alternative): the stores the job and the sweep write are not protected.** `live_stores.classify`
  on this tree gives `data/loop_state/phase_snapshots/<phase>/<trial>.npz` **U-UNCLASSIFIED**. The three
  `phase_*.jsonl` stores read E. In the live tree, `git check-ignore` ignores none of the four (measured
  2026-12-22). The nightly local exclude (`write_local_exclude`, CL-636) writes only a LEAVING class, so
  it would never take the snapshots. A `git clean -fd` or `git stash -u` would delete the snapshots the
  continuation resumes. Each lost snapshot then enters BHY at its capped p, the conservative side, so no
  answer turns wrong, but the control loses power.
* **G3 (alternative): a scheduled job without a single-instance guard could double-close a phase.**
  `close_phase` checks `closed_phases` and then appends, without holding a lock across both. A daemon
  cycle and a hand run on a boundary day could both pass the check and write two `phase_end` rows, and
  the reader `closed_phases` keeps the later one in silence.
* **G4 (alternative): a registered loop the estate's census cannot see.** `trading_constraint.stages_of`
  gives the runner `()` (estate) while its library `research/phase_ledger.py` gives `(1,)`, and CL-1377's
  test names any LOOPS runner left unclassed.

* **G5 (found by the closure set, not by the differential):** `health/runtime_reach.ROOTS` must name
  every LOOPS key, and each entry point arms its root in its `__main__` block (CL-1339,
  `tests/test_cl1339_runtime_reach_roots.py` red at the first after-run). It is now declared and armed.
  The differential missed it because it read the four registries a loop is known to need (LOOPS, the ghost
  pattern, STAGE_PATHS, the store classes), not every test that iterates LOOPS. The R4 step that was
  skipped is step 4, who CONSUMES the value: a LOOPS key's consumers are every reader of LOOPS. 40 test
  files and modules read it (`grep -rln LOOPS`).

What separates them: G1 is the row. G2, G3 and G4 are each measured on this tree and each follows from
registering the job. Scheduling it without them would leave a live loop writing unprotected, unclassed
stores that can double-close. So the gap is G1 with G2–G4 as its necessary parts, not a narrower G1.

## Gap

**Missing:** a standing, alarmed, single-instance daily run of the phase ledger's job, with its stores
classified and its runner classed. **What the system does today without it:** the sweep (once a release
carries W1b) indexes and snapshots every look, and nothing continues or closes. At the 2027-Q1 boundary
no phase-end BHY record is written. If someone runs it by hand, two runs can double-close a phase. The
snapshots are unclassified and unignored, open to `git clean -fd` and `git stash -u`.

**What the mechanism does that no check requires (R3):**

* Each cycle reads the run date at the I/O edge (orchestration, as `venue_fee_measure` does), so a missed
  boundary is closed by the next cycle (`open_phases`). This is anacron's catch-up, not cron's
  fire-and-forget.
* A failed cycle is a recorded row (`error`, release-stamped), and the loop goes on. It does not crash-loop.
* A second concurrent job is REFUSED, never run beside the first.
* Every report row carries the release id that wrote it.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an
append-only rewrite, and not an external send. The cadence (one cycle per 86400 s) is R-CL77-2 W1b's
*"nightly"*, already on the asked record. It sits in no decision path: the job is record-only, and no
spawn or promotion reads its stores. The store classes are ruled classes (M, E, L) applied to a new store
by reading its writer, which is the act `live_stores`' docstring requires (*"a new store is classified by
a person reading its writer, once"*). The row is **eng**.

## Pre-mortem

Assume this fix failed within a month. Possible reasons:

1. **The adopt never comes.** Hussain doesn't adopt a release carrying W1b and this build, so nothing runs
   and Q4 2026 has no live looks to close. That isn't this build's defect, but the CL-1555 row must say
   so. Mitigation: the addendum says the job is live only from the adopt.
2. **The boundary-day cost.** The first close tops up every capped look to `draws_needed(m)`, up to about
   12.7 CPU-min a look (R-CL77-2 section 3). A long close inside the daemon could be killed by a restart
   (a watched-code change) mid-close. Mitigation: each top-up is saved per look (`save_snapshot`, an
   atomic replace) before the record is appended, so a killed close resumes from the topped-up snapshots
   and writes the record once.
3. **A stale lock.** An OS lock dies with its process (Microsoft, LockFileEx, below), so a killed job can't
   hold the lock for ever. The OS may release it late, and the next cycle then refuses, records it, and
   retries the next day.
4. **The same-day restart storm.** Every watched-code change restarts the loop, and each restart runs a
   cycle at once. Continuation is idempotent toward a fixed cap (`target > ph.cap` is false once there),
   so repeated cycles spend nothing.
5. **The snapshot prefix wrongly classed.** If the folder were a staying class, the exclude would never
   take it. Mitigation: M leaves git, and `test_cl636_cl637_ignore_at_birth.py` refuses a staying exact
   entry under a leaving prefix.

## Research (graded)

The sources were fetched raw on 2026-12-22, and their bytes are hashed below. Each quote was checked
against the fetched bytes (HTML stripped to text) and was not taken from a summary.

| Grade | Source | sha256 (raw fetch) | Quote | Bears on |
|---|---|---|---|---|
| B | Davidovič, "Distributed Periodic Scheduling with Cron", *Site Reliability Engineering* ch. 24 (Google / O'Reilly 2017), sre.google/sre-book/distributed-periodic-scheduling/ (Google sells its cloud scheduling; the chapter describes its own system) | e99b3b4dd101a191 | "In general, we favor skipping launches rather than risking double launches, as much as the infrastructure allows. This is because recovering from a skipped launch is more tenable than recovering from a double launch." | G3: a second job is refused, not run |
| B | same chapter | e99b3b4dd101a191 | "anacron attempts to launch jobs that would have been launched when the system was down." | a missed boundary closed by the next cycle (`open_phases`) |
| B | same chapter | e99b3b4dd101a191 | "Cron job owners can (and should!) monitor their cron jobs" | registration in LOOPS is the alarm (`daemons_down`) |
| B | Microsoft, LockFileEx documentation, learn.microsoft.com (Microsoft sells Windows) | f71efbec0b8e169f | "If a process terminates with a portion of a file locked or closes a file that has outstanding locks, the locks are unlocked by the operating system. However, the time it takes for the operating system to unlock these locks depends upon available system resources." | pre-mortem 3: a killed job's lock is freed, possibly late |
| B | Python documentation, `msvcrt` (the PSF distributes CPython; no product sold, graded B as vendor docs) | d8b47591ae69b08e | "LK_NBLCK ... Locks the specified bytes. If the bytes cannot be locked, OSError is raised." | `pair_lock` is non-blocking per attempt; a short timeout refuses at once |

**The source arguing the other way.** The same chapter says *"failure to launch is acceptable for some
cron jobs but not for others"* and that the trade-off between skipping and double launch has *"no single
answer that fits every situation"*. A skipped close would be a defect if nothing caught it up. Here a
skipped cycle is caught up by the next one (`open_phases` closes every ended phase without a record), so
skipping costs only a day. A double close writes a second append-only record that cannot be struck from
the store. So for this job the chapter's general preference holds. Grade A on single-instance
scheduling: none found. These are engineering-practice sources, decided on the estate's own measurements
below (D) with B shaping them.

## Reconciliation

* **Code:** the job exists and the module calls it nightly. No LOOPS entry, no ghost-pattern entry, no
  STAGE_PATHS entry, no store class for the snapshots, and no release stamp on its row.
* **Vault:** CL-77 (5), as ruled, is a phase-end BHY over every look (note under addendum 481). R-CL77-2
  W1b (provisional) puts the work in a nightly job. CL-1555 records it as unscheduled.
* **Research:** skip over double-launch, catch-up after downtime, and monitor the job.
* **Where they disagree, and why:** the vault and the module say *"nightly"*, and the code runs it never.
  This is an **unbuilt intent**: W1b stopped at the one-shot because scheduling was logged as its own row.
  The settled ruling on *how* to schedule is R-CL780-1 D1 (addendum 1609 item 2): a standing loop is
  registered in `LOOPS`, and D3 (cron) re-opens R-F72-1. So the job goes into `LOOPS`, not into a
  scheduled task. That re-opens no ruling.

## Own measurement (measured on this tree, 2026-12-22, wt-A9 at d8fd3436)

* `scripts/daemon_manager.py`: zero matches for `run_phase_ledger`.
* `live_stores.classify`: `phase_looks.jsonl`, `phase_end_control.jsonl` and `phase_continuation.jsonl`
  are E-EVIDENCE-LEDGER, `phase_snapshots/2026-Q4/x.npz` is **U-UNCLASSIFIED**, and the loop log path is
  L-LOG.
* Live tree `git check-ignore -v`: the `phase_*` stores are not ignored (only `bg_progress.jsonl` of the
  set asked was).
* `trading_constraint.stages_of`: the runner gives `()`, and `research/phase_ledger.py` gives `(1,)`.
* `tests/test_release_rows.py`: every LOOPS name must declare a writer that stamps the release.
  `run_phase_ledger.py` carries neither `stamp_row` nor `release_id_here`.

## Simulation

No figure, threshold or policy moves. The cadence is W1b's asked *"nightly"*, the budget default is
unchanged (reported, not enforced), and the job decides nothing. Its plant and twin run the job's real
path.

**Simulation leg (planted run):** tests/test_cl1555_phase_ledger_scheduled.py

## Break-test before adopting

* **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none. The build changes no
  statistic and no look count. Continuation is the same trial's stream (R-CL77-2).
* **Cost differences:** CPU only. It is R-CL77-2's measured 62–166 min a day, now in its own process and
  off the creation loop's thread, which is what W1b chose it for.
* **A settled ruling it re-opens:** none. It applies R-CL780-1 D1, registration in LOOPS.
* **An existing module it duplicates:** none. It reuses `pair_lock` (`governance/locked_append.py`),
  `stamp_row` (`governance/live_root.py`), the `LOOPS` registration and the `AFTER_CENSUS_PREFIX` table.
  `tools/capability_inventory.py --check "single instance"` names only `daemon_manager` itself.

**Agreement:** the three legs agree. The code shows a built job called by nothing. The vault rules the
control and asks for it nightly. The B sources say to run it watched, catch up a missed day, and refuse a
double launch. The one disagreement, skip against double launch, is resolved for this job by its own
catch-up (`open_phases`), which makes a skip cost a day and a double close permanent.
