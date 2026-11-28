# R-CL720: two clocks spun the close runner forever, and a per-test deadline for the close

Session A9, worktree wt-A9, 2026-11-16. Cluster F140-CLOSE-COST. amos-assistant asked, on Hussain's word: (1) identify the test that held F96 run 1 and F114 run 1, each with ONE xdist worker at about 40 h of CPU, empty output and 34 closes queued; (2) give the close a per-test timeout. The row CL-720 was logged through the door (vault 2a168476).

## Route (R4)

**Claim:** a test in the close's selection never returns. It stopped at step 1, our own data. My own focused run of 2026-11-13 20:12Z, which had nothing to do with the closes, held worker pid 94640 at about 61 h of CPU with no child processes, while its 11 siblings sat at 3 to 40 s. Its 12 files were rerun with a scratch faulthandler plugin (300 s, exit=True). Result: 302 passed, then `worker 'gw2' crashed while running 'tests/test_cl611_rerun.py::test_the_runner_queues_and_runs_the_rerun_once_the_causes_clear'`, with the stack in `tools/close_queue.py` `run_runner`'s loop (reading the record through `durable_replace.read_shared_bytes`).

**FILE and QUOTE:**
- `tools/close_queue.py` `run_runner.reruns`: `now = clock()` ... `row = CQ.rerun(path, j, head=head, t=_now())`;
- `adaptive_apex/governance/close_queue.py` `rerun`: `ok, why = rerun_eligible(job, jobs, _epoch(t) or 0.0)`;
- `tests/test_cl611_rerun.py:77`: `clock=lambda: T0 + 60`, `poll=0`, with `FIN = "2026-11-10T00:00:00Z"` and `RERUN_WINDOW_S = 72 * 3600`.

Step 2, the docstring (`run_runner`: "exits when none is left"), contradicts what happens. By clause (a), that contradiction is the finding.

## Differential

1. **The test's frozen clock is wrong.** The test fakes `clock` but not `_now`, so the two disagree once the wall clock passes FIN + 72 h.
2. **The runner reads two clocks in one decision.** Eligibility is judged at `clock()`, and the queueing re-judges at the wall clock.

What separates them: in production `clock=time.time`, so (2) is harmless there today. But the runner is the thing that takes a `clock` parameter (S8: thread time as a parameter), and it ignores that parameter on one call. Fixing the test alone would leave a runner that lies about its own clock. The gap is (2). (1) is only where it showed.

Also ruled out: a slow test. No test in the durations store ran past 795.6 s, and this one ran 0.6 s while its window was open.

## Gap

**Missing (a):** one clock per runner decision. **Today:** the injected clock calls a close pending; the wall clock refuses its re-run; `QueueRefused` is caught and printed; the `RERUN_CHECK_S` throttle on the frozen clock skips every later check; `waiting` stays True; and `poll=0` spins.

**Missing (b):** any bound on a test's run inside a close. **Today:** `handoff_check.run_pytest` runs pytest with its output captured, so one never-returning test holds a slot until a person kills it by PID, and prints nothing while it does.

## Classification

This is engineering. It moves no money, places no venue order and touches neither the universe nor compliance. It amends neither §51 nor §46.3 and rewrites no append-only record. `DEADLINE_S` is a new number, but not in a trading decision path: it bounds a test run, and a test cut by it reads FAILED and named, which the close already handles as a red. It is a PROVISIONAL for Hussain, as amos-assistant asked.

## Pre-mortem

Assume this failed within a month:
- **A legitimate test exceeds 3,600 s on a loaded machine** and fails a close. The measured maximum is 795.6 s. The red names the test and its stack, and the override `AMOS_TEST_DEADLINE_S` exists.
- **A hang in C code holding the GIL.** faulthandler's watchdog is a C thread and still fires, but a process stuck inside a kernel call may not exit cleanly. The run then still ends at the next layer: the queue's attempt cap.
- **Another frozen-clock test with poll=0 elsewhere.** The deadline turns it into a named red within an hour instead of days.

## Research, graded

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, *An Empirical Analysis of Flaky Tests*, FSE 2014 (peer-reviewed; its categories are replicated by later studies) | "Time" is a root-cause category of flaky tests: a test that depends on the system clock passes or fails by date | This bug is that category, with a hang instead of a failure. The fix is to remove the dependency (one injected clock), not to retry. |
| B | pytest-timeout's own documentation (volunteer-maintained, sells nothing; not installed here) | Per-test timeouts are standard practice. **It argues the other way:** a timeout is a safety net that hides slow or hanging tests unless the hang is also fixed, and its thread method can leave state behind | Both are done here: the hang is fixed at its cause, and the deadline only bounds the next one. `exit=True` ends the worker, so it leaves no half-run state in a live process. |
| E | faulthandler's `dump_traceback_later(exit=True)` per test, as the close's deadline | (pre-registered by the plant below) | Built. |

## Reconciliation

- **Code:** two clocks, no bound.
- **Vault:** S8 says thread time as a parameter; CL-611's ruling (addendum 1110) asks for a re-run within a window.
- **Research:** a time-dependent test is a known flaky class (A), and a timeout is a net, not a fix (B).

Why they disagree: an unbuilt intent. `run_runner` took a `clock` parameter for S8 but did not use it on the queueing call, which was written with the module's `_now()` helper.

## Own measurement

Measured on this machine, 2026-11-16:
- the stuck workers' CPU: about 40 h each (amos-assistant) and about 61 h (my pid 94640);
- the faulthandler rerun: 302 passed, 1 named;
- the durations store `data/governance/test_durations.jsonl`: 2,691 session rows, with the slowest single test at 795.6 s (`tools/suite_time.py slow`).

Replaying those rows against the deadline: 0 recorded tests would have been cut at 3,600 s.

## Simulation

No Monte Carlo is owed: no trading figure or policy moves. The deadline's figure was checked by the replay above, and the plant runs a real never-returning test through the close's own `run_pytest`:
- the run ended in seconds, failed and named the test;
- the twin (healthy tests) passed;
- the clock plant, with the wall clock set past the window and the loop's passes counted, is RED on 9ce76848 in 0.6 s and green after the fix.

## Build

- **(a)** `tools/close_queue.py`: `reruns` passes `t=_iso(now)`, the same clock that found the close eligible. The new `_iso` gives an epoch in the record's time form. In production `clock=time.time`, so nothing changes there.
- **(b)** `adaptive_apex/governance/test_deadline.py`, loaded by `handoff_check.run_pytest` with `-p`. Before each test it arms `faulthandler.dump_traceback_later(DEADLINE_S, exit=True)` and disarms it after.
  - `DEADLINE_S = 3600`, chosen a priori at about 4.5 times the measured slowest test of 795.6 s.
  - `AMOS_TEST_DEADLINE_S` overrides it; 0 disables it.

**What it does that the check does not require (R3):** the deadline names ANY future hang in any close, with its stack, and bounds it at an hour, whatever caused it. The clock fix makes the runner obey S8 on every date, not only in this test.

**Agreement:** all legs agree. The faulthandler measurement named the test and the loop, and its stack sat in the runner's loop. The code reading found the two clocks. The A source names time-dependence as a known class. The B source's warning (a timeout hides hangs) is answered by fixing the cause as well as adding the net. **Disagreement:** none on the cause. The deadline's value is a priori and goes to Hussain as a provisional.
