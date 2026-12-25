# R-F107 — one process per standing loop per store, a stop read back, and a survivor the manager can see (CL-1238, CL-1281, CL-1354)

Session A5, worktree wt-A5, cluster F107-CODE-IDENTITY, dispatched from batch B-2026-12-24a (Hussain, 2026-12-24).
Base 18bbdc581. Written 2026-12-25.

## Route (R4)

The three defect claims, each with its file and quote:

- **CL-1238.** `scripts/daemon_manager.py` `stop` at the base: `if _alive(rec): _kill(rec["pid"])`, then
  `os.remove(_pid_path(name))` and `return f"{name}: stopped (pid {rec.get('pid')})"`. The kill's answer is
  never read back. `adaptive_apex/alerts/queue.py` `plan` resolves every open key this process's rules do not
  raise, so a second notifier on other rules resolves the first one's incidents.
- **CL-1281.** No reader of the per-row `release` stamp exists (`live_root.stamp_row` writes it; a search of
  `adaptive_apex/`, `scripts/`, `tools/` for a reader of interleaving found none, `tools/capability_inventory.py
  --check "release stamp"` names only the promotion checker and a simulation).
- **CL-1354.** `adaptive_apex/runtime/process_identity.py` `loop_of`: `if key != _canon(os.path.join(root,
  largv[0])): continue` and `return Identity(NOT_LOOP, reason="script is not this root's loop file")`. A loop
  under the previous release folder is NOT_LOOP to the current manager. `status` reads `_read_pid` only.

Steps, in order:

1. **Our own cached data** (answered most of it). `data/daemon/deploy_decisions.jsonl` on the live tree: the
   2026-11-19 RESTART_RELEASE and START rows of 15 loops, 09:58:05Z to 09:59:31Z, and no row between 02:00Z and
   09:58Z. `data/governance/releases.json` history: adopt 9af1181, **rollback to b88fad4**, re-adopt 9af1181,
   all dated 2026-11-19. `artifacts/release_inventory/r20261111-b88fad4/2026-11-11T121342.json` and
   `r20261118-9af1181/2026-11-19T020848.json`, both `"hermetic": false`.
2. **The docstring.** `daemon_manager.ensure`: "Clears ghosts first so a stray holding a log handle can never
   block a fresh start". The sweep is meant to clear strays; it cannot name one outside its own root.
3. **The provenance and its scope.** The rows' own caveat: "Cause of the surviving old process: NOT
   established". The release record's rollback is a fact the rows did not weigh (below).
4. **Who consumes the value.** `alerts/queue.plan` (resolutions), `t1_paper` (the Stage 1 book), the adoption
   smoke (a person reading `status`).
5. **The store that records what actually happened.** The ledger note of 2026-11-19, "an ACCIDENTAL ROLLBACK
   and its reversal": *"No ensure ran in between, so every loop stayed on 9af1181e throughout."* So the b88fad4
   rows after 09:59Z are NOT the rollback: no manager acted on it (no RESTART_RELEASE row back to b88fad4).
   They are survivors, as the rows said.
6. **The ledger, for the pre-adoption writes.** CL-1238 called the 11-11 12:21Z and 11-19 02:17Z rows
   "one-shot cycles of a new release run before adoption" with no cause. Step 1 answers it: each follows a
   **non-hermetic path inventory** of that release (12:13:42Z and 02:08:48Z), which runs one pass of every loop
   against the live stores. **That cause is already closed by CL-960** (`tools/release.py` `_inventory`:
   *"only the ADOPTED current release runs against the live stores. Any other release ... runs its one pass on
   an estate copy"*). It is recorded here, not rebuilt.
7. External research: below.

**Clause (a), a contradiction between two owners:** the release record carries a rollback the ledger says
was never acted on. Both hold: the act was recorded, and no loop moved. The writer census below therefore
ANNOTATES a return whose pair a rollback act names and never removes it from the count.

## Differential (two or more candidate gaps, and the evidence that separates them)

| # | Candidate | Evidence for | Evidence against | Verdict |
|---|---|---|---|---|
| D1 | The accidental rollback to b88fad4 started b88fad4 loops | the record has the rollback, dated 11-19 | no RESTART_RELEASE or START row back to b88fad4; the ledger: "No ensure ran in between" | rejected |
| D2 | The kill at RESTART_RELEASE did not take, and `stop` reported "stopped" | R16 sandbox: taskkill made to refuse reproduces every signature (old and new write; second ensure 'unchanged'; status shows only the new pid; ghost_kills 0 rows); the 11-19 pass was the only cutover not run by the task | WHY the kill failed is not measured (command lines unreadable from a session) | the mechanism, cause of the refusal open |
| D3 | The old process exited slowly | none | R16 sandbox: a loop blocked in a 20 s long poll dies the same; writes continued 16 min | rejected |
| D4 | A non-hermetic inventory ran loops on the live stores | 11-11 and 11-19 inventory records `hermetic false`, each minutes before the pre-adoption rows | — | the cause of the PRE-adoption rows; closed by CL-960 |

What the build must not depend on: the cause of D2's refusal. Whatever refused the kill, the defect in our code
is that the manager reported and recorded it as done, started a second process beside it, and nothing could
see the survivor.

## Gap (R3)

**What is missing:** a standing loop is not a single writer of its stores. Nothing stops a second process of
one loop from writing beside the first, the manager's stop is not read back, and the manager's sweep and
`status` cannot see a process outside its own release root or one whose command line it cannot read. No
reader of the `release` stamp names the stores two releases interleaved.

**What the system does today in its absence:** at a cutover whose kill fails, it deletes the pid record,
starts the new release beside the old, records RESTART_RELEASE and START as if clean, and `status` and the
adoption smoke report every loop on the new code. Both processes write the same stores (the outbox, the
Stage 1 book) until something outside the estate ends the old one.

## Classification

Against the delegation interval: no money, no venue order, no change to the universe or to compliance, no
§51/§46.3 amendment, no append-only rewrite, no external send, and **no new number in a decision path**:
`ACQUIRE_TIMEOUT_S` (5.0 s) and `POLL_S` are the venue account lock's, imported, with their measured basis
(`research/R-F28-live-path-residue.md` §3); `REAP_WAIT_S` (1.5 s) is the manager's own existing reap wait;
`REFUSED_EXIT` = 75 is sysexits.h EX_TEMPFAIL (B, BSD) and no decision reads it. **The build is eng.**

**One governance question it raises, NOT decided here (S10):** on bar date 2026-11-18 two code versions stepped
legs of the held Stage 1 book (t1_state rows 30611-30612 by b88fad4). Whether that cohort's evidence stands is
Hussain's (C08). It goes to amos-assistant as FOR HUSSAIN with no recommendation of mine on the cohort.

## Pre-mortem: "this fix failed in a month; why?"

1. **A loop refuses itself after a crash.** The OS releases the lock late. Measured for the account lock
   (40 trials): max 0.380 s after a force-kill, against the 5 s wait. Accepted.
2. **A one-shot run an operator relies on is refused.** Any second invocation of a loop script on a store its
   loop writes now exits 75. `--reading` is exempt (it writes nothing); every other flag takes the lock. Over-
   exclusion fails closed; the line printed names the holder.
3. **The path inventory of the adopted release goes quietly shallow.** Its pass of each running loop now stops
   at the lock. Fixed in this build: `path_inventory.condition_holds` reads a pass that exited 75 as
   `lock_refused` and the condition does NOT hold (run `--hermetic`).
4. **The sweep kills something it should not.** A lock holder is cleared only when its ancestry was READ and
   no recorded pid owns it AND its own record names a superseded release root (`HOLDER_NOT_A_RELEASE`
   otherwise). A twin found the first draft killing a hand-run under the live tree; fixed before landing.
5. **A survivor that does not take the lock** (the running release predates this build) is seen only by the
   command-line sweep across sibling release roots, and not at all when its command line is unreadable.
   That gap closes once every running loop carries the lock, i.e. one adoption after this lands.
6. **Locks are per store:** a hermetic copy and a worktree have their own, by design. A process that writes
   the live store from elsewhere without the lock is unexcluded; the census reads what it leaves.

## Research, graded (addendum 411; full text only, addendum 1833)

The exclusion primitive is the venue account lock's, already researched and graded in
`research/R-F28-live-path-residue.md` (rows cited, not restated): The Open Group `fcntl()` (**A**, *"shall
be removed when ... the process holding that file descriptor terminates"*); Microsoft `LockFileEx` (**B**,
Microsoft sells Windows; *"the locks are unlocked by the operating system. However, the time it takes ...
depends upon available system resources"*); Linux man-pages `flock(2)` (**B**); systemd `daemon(7)` (**B**,
the project describing its own design; *"must be implemented in race-free fashion"*); Kleppmann 2016
(**C**, practitioner blog; against leases). The kill side is CL-1462's note
(`research/R-CL1462-ghost-sweep-fails-closed.md`): Microsoft `taskkill` (**B**: gives *"no return-code
contract, and no promise the process is gone when the command returns. Hence the read-back"*), Microsoft
Job Objects (**B**) and systemd.kill(5) (**B/C**), the latter two **arguing the other way**: end a unit by
kernel membership, not by a pid read.

| # | Source | Grade | What it says here | Interest named |
|---|---|---|---|---|
| S1 | The Open Group, `fcntl()` (via R-F28) | A | the OS removes the lock at the holder's death, crash included | none: a standard |
| S2 | Microsoft, `LockFileEx` (via R-F28) | B | release on death, timing load-dependent: a bounded wait | Microsoft sells Windows |
| S3 | systemd `daemon(7)` (via R-F28) | B | a pid file must be judged stale race-free; a lock avoids the race | none sold |
| S4 | Kleppmann 2016 (via R-F28) | C | a time lease lets a paused holder write after expiry; **argues for FENCING TOKENS** at the store | none sold; read, shaping nothing |
| S5 | Microsoft `taskkill` (via R-CL1462) | B | no read-back promised | as S2 |
| S6 | Microsoft Job Objects; systemd.kill(5) (via R-CL1462) | B | the other way: ownership and stop by kernel membership | as S2; systemd none |
| S7 | BSD `sysexits.h` | B | EX_TEMPFAIL 75, "temporary failure" | none sold |

The same grades, keyed by grade:

| Grade | Rows | Interest named |
|---|---|---|
| A | S1 | none: an open standard |
| B | S2, S5, S6 | Microsoft documents and sells its own OS |
| B | S3, S7 | none sold: the systemd and BSD projects document their own designs |
| C | S4 | none sold: a practitioner's blog, read and shaping nothing |

No new source was fetched: every claim the build rests on is already in a committed graded note. Nothing new
is graded A; the decision rests on S1 (A), our own store, and the planted reproduction.

## Reconciliation (code, vault, research)

- **Code** (what runs): the pid record is the only identity the manager reads; `stop` is unchecked; identity
  is anchored to the manager's own root.
- **Vault** (what was ruled): CL-244 (one release current; a running loop on OTHER code is replaced), CL-211 /
  CL-540 / CL-1462 (a read that failed is never a kill; a kill is recorded only when read back). **`stop` is
  the fourth read of the same decision and never got the rule** — the sweep's kills were read back by CL-1462,
  the manager's own stop was not. An unbuilt intent, addendum 411's second cause.
- **Research:** S1-S3 say exclusion belongs in an OS lock released at death, which the estate already built
  once (F28) for a different resource. S4 and S6 argue for stronger designs (fencing at every store; kernel
  membership). **Why the disagreement is not a reason to build those:** fencing needs every one of ~150 append
  sites (F200's census) to read a token; the lock gets the same exclusion at the one place every loop starts.
  Kernel membership is CL-1462's LEFTOVER, unchanged here.

## Own measurement (this tree and the live store)

Derived from data, read-only, the live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, 2026-12-25:

- `py -3.14 tools/writer_census.py --data <live>/data` (the new census): **14 stores** carry a return to an
  earlier release, the same 14 R12 counted on 2026-12-09 (alerts/outbox 10 returns over 5 releases,
  tester/t1_state 2 returns at rows 30611-30612 and 30613-31206, ...). The 2026-12-08 cutover to 0ba5bb7 shows
  no return in any store. One store over 400 MB skipped and named: `loop_state/bg_parked.jsonl`.
- `deploy_decisions.jsonl`, `releases.json` and the inventory records as in Route step 1.

## Plants and simulation leg

`tests/test_f107_loop_lock.py`, on REAL processes in a temp estate: a live tree whose `data/` is the store and
two release folders whose `data/` is a junction onto it, the manager's ROOT redirected (as F69 and CL-1462 do).

**Plants**, run on the base 18bbdc581 (an export of the commit in the scratchpad with this test file beside it):
all seven RED there, for the reason each names:
- `test_plant_f107_two_releases_of_one_loop_never_both_write_one_store`: `two processes of one loop wrote one
  store: {46144, 52588}`.
- `test_plant_f107_a_kill_that_did_not_take_starts_nothing_beside_it` (taskkill made to refuse, as R16):
  `the pid record forgot the process that still runs: restarted -> tester: STARTED pid 18100`.
- `test_plant_f107_a_superseded_release_loop_is_seen_and_cleared`: `invisible to the sweep: []`.
- `test_plant_f107_status_names_a_lock_holder_the_manager_did_not_record` (command line unreadable): status
  printed no survivor.
- `test_plant_f107_every_standing_loop_takes_its_lock_in_main`: all 17 `LOOPS` scripts missing.
- `test_plant_f107_census_names_a_store_two_releases_interleave` and
  `test_plant_f107_inventory_reads_a_lock_refused_pass_as_not_run`: absent at the base (ImportError,
  KeyError 'lock_refused').

**Twins**, green on the base and with the build: one loop writes and a successor takes the lock after it has
gone; a kill that took replaces the process; the recorded loop holding its own lock is no survivor; a hand-run
under the live tree is never killed.

With the build: 11 collected, 11 passed.

**Simulation leg (planted run):** tests/test_f107_loop_lock.py

**Simulation leg, gates re-run.** No figure or threshold moves (every number is reused, see Classification);
the policy moves from "a stop is assumed" to "a stop is read back" and from "any number of processes per loop"
to "one". The gates over the code this changes are re-run unchanged: F69's identity gate
(`scripts/mc_f69_ghost_identity.py`) over `_candidates`, and the CL-1462 and CL-540 sweep tests, inside the
focused set recorded in the addendum.

**Scenarios the research covers and this build does not:** fencing at the store (S4) and kernel-membership
ownership (S6).

## Break-test before adopting (drill step 14)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none apply; nothing is fitted or
  chosen. n = 1 cutover with survivors (3 loops) is the evidence of harm, and the mechanism does not depend on
  it: the plants are the R16 signature reproduced.
- **Cost differences:** one lock open per loop START (not per cycle); `status` and `ensure` probe 17 locks
  (one open + one non-blocking lock call each). `stop` waits up to the existing 1.5 s reap wait for the
  read-back, which restart already slept.
- **A settled ruling it re-opens:** none. CL-244's replacement rule is unchanged (a loop on other code is
  replaced); it is now replaced only when the old one is seen to have gone. CL-1462's fail-closed rule is
  extended, not changed. CL-960 is cited, not touched.
- **An existing module it duplicates:** none. `account_lock.py` is REUSED (its primitive, timeout and poll
  imported); a second copy of the OS-lock code was refused. `append_census.py` is a different object (static
  append sites, not release stamps). `deploy_gate` records the new STOP_UNCONFIRMED through its own recorder.
- **Findings against the first draft, fixed before landing:** (1) the census LABELLED a return "rollback"
  when a rollback act named the pair, which would have explained away the 11-19 survivors (Route clause (a)):
  now an annotation, every return counted. (2) the lock-holder sweep killed a hand-run under the live tree
  (the twin caught it): a holder is cleared only under a superseded release root. (3) the adopted inventory
  would have read a lock-refused pass as a pass: `condition_holds` now names it.

## What the mechanism does that the check does not require (R3)

- The lock is taken by EVERY standing loop, not the three of 11-19, and it excludes a second process however
  it was started: a survivor, a hand-run one-shot, a second manager, an inventory pass.
- The holder names itself (pid, create time, release, root, script, argv, started), so the next survivor is
  identified whether or not its command line can be read, and every refusal is a row naming the holder.
- `STOP_UNCONFIRMED` carries taskkill's return code and what it said: the next failed kill records the cause
  the 11-19 one did not.
- The census is a standing reading of all 14 affected stores and any future one, not only the outbox.

**Agreement:** the store, the code and the research agree on the mechanism: the store shows two writers at
the one cutover whose kill failed and a clean one since; the code reported a stop it never checked; S1-S3 say
exclusion belongs in an OS lock released at death. **They disagree on its ceiling:** S4 argues the store
itself should refuse an older writer (fencing), and S6 that a stop should act on kernel membership; neither is
built (LEFTOVERS). And no source or store establishes WHY the 11-19 kill failed: it stays a hypothesis, and the
decisive test is the S4U task run that needs Hussain's elevated session (CL-1238's dated note, 2026-12-10).

## LEFTOVERS (for the addendum)

- The cause of the 2026-11-19 failed kill: the S4U test, Hussain's elevated act (CL-1238 dated note).
- The Stage 1 cohort's two legs stepped by b88fad4 on bar date 2026-11-18: Hussain's (C08).
- No alert or health question reads the census or STOP_UNCONFIRMED yet: a reading and a record only.
- Fencing at the store (S4) and kernel-membership stop (S6): not built.
- The lock is effective for a survivor only once the running release carries it: one adoption after landing.
