# R-CL861 — a close's FIRST run on a stale pin (CL-861), a machine stop read as the close dying, and the per-test deadline (F140, session A9, 2026-11-19)

Handed by Hussain through amos-assistant, 2026-11-19: *"F140's FIRST job is the close queue, before CL-857 and
CL-676 ... Take, through the drill: (1) first runs at the tip, under CL-673's rule; (2) a per-test deadline inside
closes, coordinating with A7's CL-860; (3) a run killed by a machine stop is DIED-ENV and re-queued, not handed
back. Log (2) and (3) through the door if they aren't covered."* Tree wt-A9, synced to the tip b4f12a5b before the
claim. Kept throughout: **a cause never changes a verdict** (R-F91-7), CL-611's re-run cap and eligibility, CL-675's
submit rule, and `MAX_ATTEMPTS` for a close that dies by itself.

## 1. Route (R4)

**Claim (1), CL-861.** A queued close's first run tests the commit pinned at submit, however long it waited.
- FILE `tools/close_queue.py` `repin_rerun`, its docstring: *"A first close keeps its submitted pin."* The body:
  `if not job.rerun_of: return job.at_head`.
- FILE `tools/close_queue.py` `run_runner.start`: `pin = repin_rerun(path, job, working_tip(live) if job.rerun_of
  else None, _now)`.
- Step 2 (the failing thing's own docstring) and step 3 (provenance and its scope) answer. CL-673's note,
  `research/R-F140-rerun-pin-and-env-label.md`, says why a first close was left out: *"the start path had to stay
  free of git for first closes"*. That was a regression workaround (`test_cl599_close_results.py` patches
  `subprocess.Popen`, and a git call on every start broke it), not a ruling. Clause (a) does not fire: the code and
  the note agree on what runs; the request is that it should run otherwise.

**Claim (3).** A run whose process was ended by a machine stop is counted as the close dying.
- FILE `adaptive_apex/governance/close_queue.py` `fold`: `j.state = QUEUED if j.outcome == DIED and j.attempts <
  MAX_ATTEMPTS else DONE`.
- FILE the same, `MAX_ATTEMPTS`'s comment: *"one restart and one more covers a machine stop during a retry; a third
  death says the close itself is what is dying."*
- Step 5 (the store that records what happened) answers: section 7. Every machine stop spends one of three runs, so
  two stops in one close's life leave one run, and a third hands back a close that never failed.

**Claim (2).** A test that never returns holds a close slot. Steps 3 and 5 answer it as **already built**:
- FILE `adaptive_apex/governance/handoff_check.py` `run_pytest`: *"every test runs under `test_deadline`'s per-test
  limit, so a test that never returns is named and ends its worker instead of holding a close slot for days"*
  (F140, this session's own build 4016f166, 2026-11-16).
- The red-cause probes run through the same function: FILE `adaptive_apex/governance/red_cause_probe.py:89`
  `ok, _tail, failed = HC.run_pytest([node], wt, env=env)`.
- Section 7 measures that no close run has hung on a test since.

## 2. Differential

For (1):
- **G1, the start path never moves a first run.** It predicts a first run's `started` row at its submit pin, at
  any queue age. The record shows it: 61 active closes, 59 queued; the one `repinned` row ever written is a re-run's.
- **G2, the submit pins stale code.** CL-675 already makes a submit pin the tip as of submission. It predicts a
  stale pin only for old submits. Refuted as the whole cause: closes submitted on 2026-11-18 are hundreds of
  commits behind too. They became stale WAITING, not at submit.
- **G3, the queue is too slow, and the pin is a symptom.** True in part: the 21 to 4 per day fall is real. But a
  faster queue still runs a two-day-old pin. G1 is the gap this row names; throughput is CL-676's and the
  localisation cost in section 7's last point.

For (3):
- **D1, the fold cannot tell a machine stop from a close that dies.** It predicts a DIED row at the first runner
  pass after each boot. It is borne out four times (section 7).
- **D2, the close itself crashes on start-up.** That predicts an empty output and a death in seconds, which is the
  2026-11-16 form (F142, F98 runs 2 and 3, 0 bytes). Those are a different death, not a machine stop: no boot event
  falls in their windows. They stay counted. D2 is not this row.

## 3. Gap (R3)

**(1) Missing:** the runner has no rule that a FIRST run reads the working line as it is when the run starts.
**Today:** it runs the submit pin, so each stale close proves reds that HEAD no longer has. The owner gets a
NOT_CLOSED, resubmits, and waits again in the same queue. F125 run 2 (pin f301232f) went NOT_CLOSED on 6
`test_f132_station_timing` reds fixed at 4deb6bfc, which is not an ancestor of its pin.

**(3) Missing:** the queue has no notion of a death the CLOSE did not cause. **Today:** a machine stop spends one of
three attempts, and the close is handed back as DIED after the third, with nothing in it to act on.

**What the mechanism does that the check does not require:** the runner moves every run, first or retry, to the
tip only when the tip CARRIES the pin (`merge-base --is-ancestor`), and never past an explicit `--at`. A lookup that
fails keeps the pin and never stops a close. A machine-stop death is proven from two recorded facts (the process's
own `create_time` against the machine's boot time), never guessed from timing. It is labelled on the record and
does not spend the cap.

## 4. Classification

None of the delegation interval's classes apply. No money, venue order, universe or compliance; no §51 or §46.3
amendment; no append-only rewrite; no external send. **No new number:** (3) adds no cap. A machine-stop retry is
bounded by reboots, since one run can be killed by at most one boot, so no figure enters a decision path. The pin
rule is Hussain's direction, carried as handed. Within delegation.

## 5. Pre-mortem — this fix failed in a month: why?

1. **The tip carries a peer's red**, and a first run spends its slot on it. Accepted as CL-673 accepted it for
   re-runs: the run reads the code as it is when it runs, which is what was asked. The red is labelled PEER and is
   eligible for CL-611's re-run.
2. **A retry after a machine stop moves to a newer tip, and its finished gates are not reused.** `gate_verdicts`
   keys by pin. That costs gate time, never a wrong verdict.
3. **A close that died by itself is mislabelled MACHINE_STOP** because the runner was down when it died and a boot
   followed. Then it is retried, not handed back. Bounded: that needs a boot per retry, and the output file is kept.
   Stated as a limit.
4. **`create_time` is missing on old rows.** Then no label is given and the death counts, as before.
5. **An explicit `--at` is overridden.** Guarded: from now on the submit row records `explicit_at`, and the runner
   honours it. A row written before this build has no marker. Section 7 finds no active close submitted with `--at`
   that would be moved against its owner's choice: every active pin is an ancestor of the tip.

## 6. Research, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| B | Graydon Hoare, "The Not Rocket Science Rule Of Software Engineering" (2014); bors, then GitHub merge queue documentation (GitHub sells the merge-queue product; bors is unpaid) | a change is tested against the CURRENT tip it will land on, and re-tested when the tip moves, so a verdict speaks for the line as it is | closes here verify a cluster against the working line, so the same reasoning holds |
| B | *Arguing the other way:* reproducible-build practice, e.g. Bazel's hermeticity documentation and the Reproducible Builds project (Bazel is Google's product; Reproducible Builds is a non-profit) | a verdict should be tied to a fixed input, so a moving target cannot be reproduced | met here: the pin a run used is RECORDED (`repinned` row), so the verdict stays tied to a fixed commit; only the choice of which commit changes |
| A | git documentation, `git merge-base --is-ancestor` (the tool's own specification) | exit 0 exactly when the first commit is an ancestor of the second | the "tip carries the pin" test |
| A | psutil documentation: `Process.create_time()` and `boot_time()`, both seconds since the epoch (the library's own specification) | a process created before the last boot cannot be alive after it | the machine-stop proof |
| A | Windows System event log: Kernel-Power 41, EventLog 6008, User32 1074, Kernel-General 12/13 (the OS's own record) | unexpected stops and ordered restarts, timestamped | section 7's ground truth; not read by the code |
| D | CL-673's note E2 (this estate) | re-runs moved to the tip; first closes left at their pin only to keep git off the start path | superseded for first runs by this row |

No source was re-fetched in this session; the git and psutil semantics were checked by running them (section 7).

## 7. Own measurement (derived from data: the live `data/governance/close_queue.jsonl` and `close_runs/`, and the machine's System event log, read 2026-11-19 ~11:00Z)

- **Active closes: 61** (59 QUEUED, 2 RUNNING). Pins by submit day: 2026-11-17 41, 2026-11-18 19, 2026-11-19 1.
  - **All 61 pins are ancestors of the tip b4f12a5b.**
  - Commits behind the tip: min 1, median 466, max 468.
  - 2 of the 61 are re-runs.
- **Repins ever written: 1** (F22-20261112T094820Z-72, a re-run).
- **Machine stops against DIED runs.** The event log has stops at 2026-11-18 15:47:47Z (Kernel-Power 41, an
  unexpected stop) and 2026-11-19 10:30:09Z (User32 1074, an ordered restart). Boot is at 10:31:46Z.
  - F125-200 run 1 and F169-201 run 1 both finished DIED at 2026-11-18 15:51Z, at the first runner pass after the
    15:47 stop.
  - F84-202 run 1 and F80-203 run 1 both finished DIED at 2026-11-19 ~10:35Z, after the 10:30 restart.
  - **4 of the 6 DIED runs since 2026-11-17 are machine stops.** Each spent one of three runs. Each output ends
    mid-localisation (`red cause: locating ... over 622 commit(s)`), with no verdict.
- **The per-test deadline.** It was built 2026-11-16 (4016f166). Since then, no run ended by a hung test.
  - The longest run is F125-200 run 2 at 14.7 h, and it finished with a verdict.
  - The 59 h hangs (F96-97, F114-98) were before the build.
  - (2) is therefore covered for closes. CL-860 is the release gate's own row (A7's), and it reuses the same
    plugin.
- **Where the hours go now (stated, not built here).**
  - The runs over 6 h since 2026-11-17 spend them in red-cause localisation: 416 to 916 commits per red. These are
    `red_cause` windows from the cluster's start, probing a clean worktree per step.
  - A stale pin makes that worse: a red already fixed at HEAD is still localised at the pin.
  - (1) removes that case. The localisation cost itself is a separate gap, offered to amos-assistant as a door row
    and not built here.

## 8. Reconciliation

- **Code** (what runs): first runs keep their submit pin, and a machine stop spends the cap.
- **Vault** (what was ruled): CL-673 moved re-runs only, and CL-675 pins the tip at submit. CL-861's row and
  Hussain's direction today ask for first runs too.
- **Research** (what is known): test against the line as it will be, and keep the input recorded.

Why they disagreed: an **unbuilt intent**. CL-673's own note says why the first close was left out, and the reason
was a test that patched `Popen`, not a judgement about pins. `MAX_ATTEMPTS`'s comment shows the intent for (3): it
reserved attempts for machine stops. The code could not tell a machine stop apart, so the intent was spent on
them.

## 9. Pre-registration (written before any code)

- **P1 (CL-861): every run moves to the working-line tip at its start when the tip carries its pin.** This covers a
  first run, a retry and a ruled re-run alike.
  - One `repinned` row records both commits, `by` naming CL-861.
  - Kept: an explicit `--at` (the submit row now records `explicit_at`); a pin the tip does not carry; a failed tip
    or ancestry lookup, which keeps the pin and never stops the start.
  - *Plant:* a first run started after the tip moved runs at its submit pin. *Twin:* it runs at the tip, and the
    record shows the repin.
- **P2 (CL-861, safety): never past the pin's own commits.** A pin the tip does not carry is kept, and no row is
  written. *Plant:* an ancestry check that always says yes moves a non-ancestor pin. *Twin:* it is kept.
- **P3 (machine stop): a DIED run whose process was created before the machine's last boot is DIED with `env:
  MACHINE_STOP`.** It does not count toward `MAX_ATTEMPTS`; it is QUEUED again, never DONE. Any other death counts
  exactly as before.
  - *Plant:* three machine-stop deaths hand the close back DONE/DIED. *Twin:* it is QUEUED with its three runs
    recorded, and a close that dies by itself three times is still DONE/DIED.
- **P4 (no wall clock, S8):** the boot time is read once per runner pass from `psutil.boot_time()` and passed into
  the pure `tick`. `tick` without it behaves exactly as before.
- **Simulation:** `scripts/mc_cl861_close_pin_and_machine_stop.py` over seeded queues (submit pins along a line,
  tips moving, explicit `--at`, non-ancestor pins, machine stops interleaved with self-deaths). Checked against the
  generator's own labels. One plant per clause.
- **Kept, unmoved:** R-F91-7, CL-611's cap and eligibility, CL-675's submit rule, `MAX_ATTEMPTS`'s value, and the
  gate-red path.

## 10. Built (session A9, 2026-11-19, on b4f12a5b, then synced to d1a92fb1)

- **P1, P2.** `tools/close_queue.py`:
  - `repin_at_start` replaces `repin_rerun`. CL-673's sentence is struck in its docstring, with the dated reason.
  - `_carries_in` asks `git merge-base --is-ancestor` of the live tree.
  - `_quiet` turns a failed lookup into None, so the pin is kept and the close starts.
  - The runner's `start` asks the tip for EVERY run. This is the git call CL-673 kept off the start path: a
    patched `Popen` now reads as a failed lookup, and the pin is kept.
  - `cmd_submit` passes `explicit_at=bool(a.at)`.
- **P3, P4.** `adaptive_apex/governance/close_queue.py`:
  - `MACHINE_STOP` and `_machine_stop` are new.
  - `tick(..., boot_time=None)` writes `env` and `boot_time` on a machine-stop DIED row only.
  - `fold` keeps `env_deaths` out of the `MAX_ATTEMPTS` count.
  - `Job` gains `explicit_at` and `env_deaths`; `submit` gains `explicit_at`.
  - The runner passes `boot_time=_quiet(_boot_time)` (psutil) on every pass.
- **What the mechanism does that the check does not require (R3).**
  - It moves retries as well as first runs.
  - It refuses to move past a pin the tip lacks.
  - It honours `--at`.
  - It never stops a close on a failed git or psutil lookup.
  - It proves a machine stop from the two recorded facts, rather than labelling any death after a boot.

## 11. Simulation

`scripts/mc_cl861_close_pin_and_machine_stop.py --run-on 2026-11-19` ran over 600 worlds (seeds 7, 11 and the run
date's ordinal, 200 each). The record is `artifacts/cl861_close_pin/mc_cl861_2026-11-19.json`.

**Verdict: GREEN, 6 of 6 plants RED.** The shipped code fails 0 of checks a to d.

| Plant | Checks failed |
|---|---|
| first run keeps its pin | a 59, b 59 |
| no ancestry check | a 24, b 24 |
| `--at` moved | a 28, b 28 |
| machine stop unread | c 101, d 162 |
| every death a stop | c 66, d 167 |
| verdict labelled | c 69, d 282 |

**Scenarios the research covered, checked against the worlds:**
- the moving-target concern (a recorded pin): the `repinned` row is check b;
- a non-ancestor pin: P2;
- a failed lookup: the `unknown` tip;
- a short-spelled pin.

None is missed.

## 12. Break-test before adopting (addendum 411's seven)

1. **Reused holdout, hindsight labels, small N per cell, uncounted trials:** nothing is estimated, so not
   applicable. The gate is a logic check, and its plants are counted.
2. **Cost differences:**
   - one git call per run start, and one psutil read per runner pass;
   - a retry after a machine stop that moves loses `gate_verdicts` reuse at its old pin. That costs gate time, never
     a verdict.
   - against these: a stale first run spent a whole slot. F125-200 run 2 took 14.7 h to prove reds fixed at HEAD.
3. **A settled ruling it re-opens:**
   - CL-673's "a first close keeps its submitted pin" was not a ruling (section 1). It is struck with Hussain's
     direction of today.
   - R-F91-7: a verdict row is never labelled. Pinned by `test_p3_a_verdict_is_never_relabelled` and the gate's
     check d.
   - CL-611's cap and eligibility, CL-675's submit, and `MAX_ATTEMPTS`'s value: all untouched.
4. **An existing module it duplicates:**
   - `submit_pin` decides the pin AT SUBMIT; this decides it AT START. Both use "the tip carries it".
   - `process_alive` already compares `create_time`. `_machine_stop` compares the same field against the boot. No
     new store, and no second notion of liveness.
5. **Broke and fixed during the build:** the gate's "every death a stop" plant first labelled a death with no boot
   time read. That is a world the shipped `_machine_stop` excludes by construction. The PLANT was corrected; the
   code was not.
6. **Broke at the commit route:** the "verdict labelled" plant first rewrote the record file in place. `safe_commit`
   refused it as a new in-place and record-writer finding (CL-275). The plant now wraps the queue's own append
   (`CQ.write`), and its count moved from d 130 to c 69, d 282, because it now labels self-deaths too.

## 13. Triangulation

- Measured on the record: 4 of the last 6 DIEDs were machine stops, and 61 of 61 active pins are carried by the tip.
- The gate says the rule does what P1 to P4 say.
- The record of CL-673 says the first close was excluded for a test's sake.

**Agreement:** the code, the vault row CL-861 and the research agree:
- a run should read the working line as it is when it starts, with the commit it read recorded;
- a machine stop is not the close's failure.

They part in one place. Item (2), the per-test deadline, is not a gap in closes: it was built 2026-11-16 and
reaches the probes too. The remaining long runs are red-cause localisation over hundreds of commits (section 7), a
separate cost not built here.

## 14. Suite

- `tests/test_cl673_rerun_pin_and_env.py`: before, 19 collected and 19 passed; after, 19 collected and 19 passed.
  Four functions were edited by identity:
  - `test_e2_twin_...`;
  - `test_e2_a_first_close_keeps_its_submitted_pin`, renamed `test_e2_a_first_close_now_moves_to_the_tip_too`,
    superseded with its docstring saying so;
  - `test_e2_a_rerun_at_the_tip_already_writes_nothing`;
  - `test_e2_the_runner_starts_the_close_at_the_pin_it_was_given`.
- `tests/test_cl861_close_pin_and_machine_stop.py`: new, 18 collected. On HEAD: 16 failed, and the 2 plants
  passed as plants. After: 18 passed.
- Focused set (`tools/suite_time.py focused --run -n 12`, test-select-4 direct, 22 files, loop census added):
  **483 collected, 483 passed.**
- After the gate's plant change, with the door files `adaptive_apex/health/benchmark.py` and
  `tools/fold_clusters.py` added (48 files): **1164 collected, 1164 passed.**
