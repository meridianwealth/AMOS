# R-CL1286: `close_queue.py status` and `report` are reads; starting the runner is a named act (F296-READ-COMMAND-STARTS-RUNNER: CL-1286)

*Session A7, worktree wt-A7, built on 671a06dc, 2026-12-24. Dispatched from batch B-2026-12-24a. The fix-loop
`take` refused the row ("not a live row in the queue": logged, not yet folded), so the cluster board governs.*

## 1. Route (R4)

**The claim, with its file and quote.** `tools/close_queue.py` at 671a06dc, `cmd_status`:
`def cmd_status(a) -> int: live = _live(); ensure_runner(live)`. `cmd_report` opens the same way. `ensure_runner`
launches `close_queue.py run` hidden through PowerShell `Start-Process` whenever a close is QUEUED or RUNNING (or
a rerun is due) and the runner lock is free. `peer_drafts`, which `report` calls with or without `--ack`, writes a
`<job>-peerN.json` file for each PEER red that has none.

1. Our own cached data: the live record (section 4) has 178 QUEUED and 2 RUNNING closes. So every `status` call
   when the lock is free starts a runner. This step does not explain the claim away.
2. The failing thing's own docstring (step 2) answers it, and it confirms the claim is real. The tool's
   docstring says *"Every command but `cancel` starts the runner if work is waiting and none is alive, which is
   how the queue recovers after a machine stop."* The side effect is DESIGNED (F140 / CL-572, 42cb5bba). It is a
   recovery path. It is not a slip. The defect stands all the same. The help text for `status` gives no sign of
   it. The estate's own lines send sessions to `status` as the place to READ failing checks
   (`adaptive_apex/governance/close_queue.py` `session_lines`: *"`tools/close_queue.py status` has the failing
   checks"*; `adaptive_apex/governance/dispatcher.py` the same). The governance module's docstring also leans on
   it: *"a runner holding only stale closes stops, and the next command starts it again"*.
   Clause (a) applies. The command's documented purpose (a read) and its implementation (a recovery act)
   contradict each other, and that contradiction is the finding.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check` was run for `ensure_runner`, `runner_state`, `runner alive` and
`read-only`. Each runner noun resolves only to `tools/close_queue.py`. No other module starts or reads the close
runner. `adaptive_apex/governance/close_queue.py` `waiter_alive` reads the WAITER lock. It does so by taking and
releasing that lock, which races a starting waiter, so the runner reading was not built on it.
`session_binding.RUNNER_STAMP_REL` (CL-676), the runner's own `{pid, create_time}` stamp, already exists, so the
build reads it instead of the lock. Commands that can start the runner, by ast
(`research/data/R-CL1286/restart_paths.py`, output `restart_paths.txt`): on HEAD they are submit, status, report
and wait. `run_runner`'s handover calls `(successor or ensure_runner)(live)`, which the bare-name scan does not
see.

## 3. Differential

- **G1: a read carries a write.** Nothing in the code separates reading the queue from acting on it. Evidence:
  the code (section 1) and the help text.
- **G2: the queue has no other recovery path, so the side effect is load-bearing.** If status were made a pure
  read, a queue left after a machine stop would strand. Evidence that separates G1 from G2: the restart paths
  that stay after the build. `wait` calls `ensure_runner` on every poll (`WAIT_POLL_S` 60 s), and the
  assistant's `close_rearm` hook keeps a `wait` armed. `submit` calls it. The runner's handover calls it. G2
  alone is false: recovery does not depend on `status`. Recovery DID lack a NAMED act, though. A person could
  only restart a dead runner by running a read and relying on its side effect. **Both gaps are real and are
  built together:** status and report become reads, and `start` is the named act.
- **G3 (rejected): the lock probe is the fault.** A read that takes and releases the runner lock to learn
  liveness could make a runner starting at that moment stand down. That is a hazard of the obvious fix. It is
  not the reported fault. The build avoids it by reading the stamp.

## 4. Gap (R3), and the measurement on our stores

**Missing:** a read-only way to learn the close queue's state, and an explicit act that starts the runner.
**Today, in their absence:** every `status` and `report` call starts a hidden runner on the main tree when work
waits and the lock is free. It can also restart a runner someone stopped on purpose. `report` writes peer-draft
files even when it relays nothing. Audit and monitoring waves told to run nothing that writes cannot use either
command.

**Measured on this tree** (derived from data, the live store
`C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\close_queue.jsonl`, read only by
`research/data/R-CL1286/measure_queue.py`, output `measure_queue.txt`, 2026-12-24 ~23:00Z): CANCELED 320, DONE
235, QUEUED 178, RUNNING 2. 180 are active and 0 reruns are pending. The runner stamp names pid 43416. A status
call today would start a runner whenever the lock is free. The record does not say which command started a
runner, so the number of runner starts that came from reads cannot be measured. That is a declared absence, and
it places no bound on that number (R4 (c)).

**What the mechanism does that the check does not require (R3):** the tests require that status and report
start nothing and write nothing. Beyond that, the build gives (i) a state line, UP/IDLE/DOWN/UNKNOWN from the
stamp, that tells a reader a queue is stranded and names the act that clears it, so no one has to rely on a
side effect; (ii) a typed `start` act that says which outcome it hit (started / nothing waits / lock held);
(iii) the corrected runner-handover failure message and both docstrings, so no line in the estate still says
"the next command starts one". An unreadable stamp reads UNKNOWN, never UP.

## 5. Classification

This touches governance tooling only. It moves no money, places no venue order, and changes no universe or
compliance decision. It makes no §51 or §46.3 amendment, no append-only rewrite and no external send. It adds no
new number to a decision path: `WAIT_POLL_S` and the lock are unchanged, and the only figure is the 2.0 s
create-time tolerance, which comes from the existing `process_alive` code. Not parked. No ruling is needed: the
command's documented purpose is the reading, and nothing was settled that this reopens (section 8).

## 6. Pre-mortem

*Assume this failed in a month. Why?*
1. A machine stops, nobody is waiting, and the queue sits stranded. **Guarded:** the next submit starts the
   runner. The assistant's armed `wait` starts it within a minute of the assistant session starting.
   `status` now prints `RUNNER: DOWN ... start it: py -3.14 tools/close_queue.py start`. A strand becomes
   visible, where before it was silently repaired by whoever happened to read.
2. A stale stamp's pid is reused by an unrelated process, so a dead runner reads UP. **Guarded:** the create
   time must match within 2 s (`_pid_alive`, the same reading as `process_alive`). Pinned by
   `test_status_reads_a_stale_stamp_as_down_and_an_empty_queue_as_idle`.
3. The runner is alive but the stamp write failed (`stamp_runner` prints and carries on). Status then reads DOWN
   or UNKNOWN while a runner runs, and `start` answers "a runner already holds the lock". The two answers
   together are honest. The state line errs toward "check" and never toward "up".
4. A relay reads `report` without `--ack`, finds a draft path that does not exist yet, and runs `log_fault`
   on it. **Guarded:** the line now says *"not written yet - `report --ack --by NAME` writes it at ..."*. `wait`,
   the assistant's usual route, still writes drafts as it always did.

## 7. Research, graded

| Grade | Source | Full text read | What it says that bears on this |
|---|---|---|---|
| A | RFC 9110, *HTTP Semantics* (IETF, 2022), §9.2.1 "Safe Methods" (a standards-track consensus specification, widely implemented, not a sales document) | yes, `rfc-editor.org/rfc/rfc9110.txt`, §9.2.1 verbatim | *"Request methods are considered "safe" if their defined semantics are essentially read-only; i.e., the client does not request, and does not expect, any state change on the origin server"*. *"If the purpose of such a resource is to perform an unsafe action, then the resource owner MUST disable or disallow that action when it is accessed using a safe request method. Failure to do so will result in unfortunate side effects when automated processes perform a GET on every URI reference"*. The purpose is *"to allow automated retrieval processes ... to work without fear of causing harm"*, which is exactly the audit wave's position. |
| A | RFC 9110 §9.2.1, same text, the qualification  | yes | *"This definition of safe methods does not prevent an implementation from including behavior ... that causes side effects ... What is important, however, is that the client did not request that additional behavior"*, for example access logging. **This scopes the rule.** A read may append its own log, but it may not perform the action the resource exists for. Starting a gate-running runner is the latter. |
| A | Candea & Fox, *Crash-Only Software*, HotOS IX (USENIX, 2003) (peer-reviewed workshop paper; its claims were followed up by the authors' own measured micro-reboot work, so the replication is by the same group, a scope noted here) | yes, the full PDF text (7 pages) extracted locally | **The source that argues the other way:** recovery should be cheap, automatic and frequent, *"it becomes acceptable for the recovery manager to crash-recover suspect components even when it lacks the certainty that those components have indeed failed"* (§3.2). So a queue SHOULD restart its runner automatically. **But the trigger is a named role.** The caller *"assumes the callee has failed and reports it to a recovery agent [5], which can crash-restart the callee"* (§3.2). Liveness comes from *"heartbeats and progress counters"* (§4). The caller reports; it does not restart. Recovery is not hidden in every client request. |

**Reconciled reading of the sources:** keep automatic recovery (Candea & Fox), but give it to the acts and the
standing waiter, which plays the recovery-manager role, and never to reads (RFC 9110). That is the build. Using
the stamp as a heartbeat-style liveness reading matches §4's heartbeat. Decided on A. No B or C source was used.

## 8. Reconciliation

- **Code** (what runs): status and report start the runner. The docstring says this is how the queue recovers.
- **Vault** (what was ruled): CL-1286 records the command as advertised for reading failing checks. F140 /
  CL-572 was ruled for "a session submits its close and is free". Its ruling ("okay let's do it then") covers
  the submit-and-detach design, and no ruling names status-as-restart. *Why they disagree:* **an unbuilt
  intent.** Recovery after a machine stop was wanted, but no act was ever built for it, so it rode on every
  command.
- **Research** (what is known): automatic restart, yes. Restart from a safe read, no.
- **No settled ruling is reopened:** recovery stays automatic (submit, wait, handover), and the named act is new.

## 9. Simulation leg

No figure, threshold or numeric policy moves, so no `mc_` gate is owed under step 13. The policy that DOES move
is which commands may start the runner. It was replayed as an exhaustive enumeration rather than sampled:
`research/data/R-CL1286/restart_paths.txt`, by ast on HEAD's copy and on the build's. Before: submit, status,
report and wait start it. After: submit, wait and start start it. Cancel and trial-stop start none, before and
after. The runner handover is unchanged. Every recovery scenario the research covers (a crash with work
waiting, a machine stop, a dead process with a live-looking pid) keeps an automatic or named path:
section 6, items 1-3, each pinned by a test in `tests/test_cl1286_close_queue_read_only.py`.

**Simulation leg (planted run):** tests/test_cl1286_close_queue_read_only.py (the restart-path enumeration above is
exhaustive, not sampled; no figure moves, so no mc_ gate)

## 10. Plants, build, proof

`tests/test_cl1286_close_queue_read_only.py`, 15 tests: 7 RED plants and 8 GREEN twins. On HEAD 671a06dc, 14
FAILED and 1 passed (`research/data/R-CL1286/plants_on_head.txt`). The one that passed is the `wait` twin, which
must stay green. After the build, 15 passed. Close-queue focused set (the ten files that exercise
`tools/close_queue.py`): 239 passed.

## 11. Break-test (step 14)

Reused holdout: none, nothing was fitted. Hindsight labels: none. Small N per cell: none, nothing is estimated.
Uncounted trials: one design was tried (stamp read over lock probe), and G3 records why the lock probe was
rejected. Cost differences: a status read now costs no launch. A settled ruling it re-opens: none
(section 8). An existing module it duplicates: none. `runner_state` reuses the stamp and the `process_alive`
reading.

**Agreement:** all three legs AGREE that a read must not start the runner. Code and vault agree that recovery
after a stop is wanted. They DISAGREE on where that recovery lived: in every command (code), or nowhere named
(vault). The research settles it on the side of a named recovery role, which the build adds as `start` beside
the waiter. One limit is carried: the record cannot say how many past runner starts came from reads.
