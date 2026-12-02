# R-CL1028: the weekly sealed-plant harness went dark after 2026-11-08 and HC.plants.harness read it GREEN (F20 / CL-1028, session A8, 2026-12-02)

*CL-1028 was logged by A10 into F20 and handed to A8 by amos-assistant on 2026-12-02. It is a health upgrade, and its needs-ruling cell reads "no".*

## Route (R4)

**The claim.** `adaptive_apex/health/plant_weekly.py`'s own docstring says: *"the receipt names the seed and its age. No complete seed is UNMEASURED, never a stale reading passed off as fresh."* The live `data/health/harness_ledger.jsonl` contradicts it. The HC.plants.harness rows for 2026-11-22 and 2026-11-29 read GREEN, *"every one of 192 cells was judged; none raised"*, with the inputs note *"read from seed 20261108, the newest sound run; fresh seed 20261129 launched: yes"*.

- **Steps 1 to 4** (our cached data, the docstring, the provenance, the consumer):
  - The docstring promises an age.
  - The receipt prints the seed's NAME only, and `"launched: yes"` is `launch_harness` returning None. That return means the Popen did not raise, not that the run happened.
  - The consumers (the health report, HC.plants.leak, CAPABILITY P3.1/P4.2) read the old seed as that week's exercise.
- **Step 5, the store, answered.** Measured 2026-12-02 on the live tree, read-only:
  - `data/plants` holds manifests and verdicts for every weekly seed from 20260930 to 20261108 and none after. `run_20261122.log` and `run_20261129.log` exist (created 03:49 and 04:28), and no `manifest_20261122.json` or `manifest_20261129.json` exists anywhere under `C:\dev\AdaptiveApex`.
  - **Every** run log is 0 bytes, including `run_20261108.log`, whose run completed (manifest at 03:40, verdicts at 05:03). So an empty log is NOT the failure sign the row names. The missing manifest is.
  - There is no `run_20261115.log` because no nightly ran from 2026-11-13 to 2026-11-16 (`data/health/runner.log` has no tier line for those days).
  - The nightly task completed 0x0 on 2026-11-22 and 2026-11-29 (HC.nightly.task_result).
  - The two runs that died were launched from the live tree: runner.log's CODE lines name trunk commits be4a4175 and ac8dccde, not the release.
- **Clause (a), a contradiction between two owners.** The docstring promises an age, and the receipt carries none. That contradiction IS the finding.

## Differential

1. **G1, the reader.** The receipt reads only the newest SOUND seed, and never asks whether a run launched on an earlier night completed. So a dark harness reads GREEN for as long as an old sound seed exists. Separated by the store: seeds 20261122 and 20261129 were launched and left nothing, and the receipt never looked.
2. **G2, the launcher.** `launch_harness` starts the run with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` only. The promotion attempt (`release_promotion._DETACHED`, 2026-10-28) and the ruled-behaviour renewal (`ruled_behaviour._DETACHED`) also pass `CREATE_BREAKAWAY_FROM_JOB`. The promotion's own comment is that this is so *"the task's one-hour limit cannot take it down with the nightly"*. Separated by the store, in part:
   - The promotion runs launched on the same nights survived (`promotion_runs/2026-11-22.log` 223,966 bytes, `2026-11-29.log` 217,752 bytes), and the plant runs did not.
   - BUT seeds 20261011 to 20261108 completed without the flag. So the flag explains the death only if something about the nightly's job changed after 11-08. That is NOT measured, and cannot be on our stores: the 0-byte logs carry no exit.
3. **G3, the harness itself** (`scripts/plant_strategies.py` failing at start). Ruled out as far as a read-only test can rule it out: under the release interpreter (`releases/_env/d444991f2ac3817a`), `plant_strategies.py --help` runs with rc 0, and the scheduled runs used the live tree's interpreter. Not ruled out: a failure inside `generate`, which would also leave no manifest and no log text.

**G1 is the named gap**, and it is certain. G2 is the probable cause of the darkness, and it is built too: it is a one-flag change that matches two sister launchers. Whether it was the cause is read by the next weekly tier (2026-12-06), through G1's own receipt.

## Gap (R3)

- **What is missing:** a reading of whether the run each weekly tier launched actually completed, and an age on the seed the week is read from.
- **What the system does today in its absence:** prints "launched: yes" and the newest sound seed's name, and reads GREEN. This happened three weeks running (11-22, 11-29, and the 12-06 tier would do it again).

## Classification

A health receipt and a launch flag. No money, venue order, universe, compliance, §51 or §46.3 amendment, append-only rewrite or external send, and no new number in a decision path. "Dark" is structural: a launched seed, from an earlier run day, with no complete seed. Tonight's own launch is excluded, because a detached run is read the week after by design. **Health upgrades need no ruling wait** (Hussain, 2026-10-05).

## Pre-mortem

Assume this failed in a month. The reasons it could have:
- (i) The dark receipt reads AMBER every week because the launcher is still killed: G2 was not the cause. The receipt then says so by name every week, and that is the correct outcome of this build.
- (ii) A launch that completes after the next weekly tier reads it would be named dark once. That cannot happen while the run takes about 1.5 hours against a week.
- (iii) A week with no nightly at all, like 11-15, launches nothing. Nothing is named dark for it, and the seed simply ages. **Stated limit:** the receipt names the age in days, and whether the nightly ran is other questions' job.

## Research (graded)

| Grade | Source | Quote | Scope |
|---|---|---|---|
| B | Microsoft Learn, "Process Creation Flags", https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags (Microsoft sells Windows; authoritative for its own API) | CREATE_BREAKAWAY_FROM_JOB: *"The child processes of a process associated with a job are not associated with the job. If the calling process is not associated with a job, this constant has no effect."* DETACHED_PROCESS: *"For console processes, the new process does not inherit its parent's console (the default)."* | DETACHED_PROCESS is about the console only; the page ties nothing about job membership to it |
| B | Microsoft Learn, "Job Objects", https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects (same seller) | *"After a process is associated with a job, by default any child processes it creates using CreateProcess are also associated with the job."* and *"if the job has the JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE flag specified, closing the last job object handle terminates all associated processes"* | A child stays in its parent's job unless it breaks away, and a kill-on-close job takes it down |
| E | Whether Task Scheduler runs the nightly's action in a kill-on-close job, and what changed after 2026-11-08 | No primary source found (the fetch found none on learn.microsoft.com) | Worth reading off the 2026-12-06 receipt: the experiment is the next weekly tier |

The other way: the job documents say a child survives unless the job is kill-on-close or terminated, and seeds 20261011 to 20261108 completed without the flag. So the flag is NOT shown to be the cause. That is why G1, the reader, is the build that must hold whatever the cause.

## Reconciliation

- **The code:** the receipt reads the newest sound seed, and "launched" means Popen returned.
- **The vault and the docstring:** the docstring rules an age and an honest UNMEASURED.
- **The research:** a job member dies with a kill-on-close job, and a breakaway child does not.
- **Where they disagree, and why:** the docstring is an unbuilt intent. The age was promised and never computed. The launcher missed a flag its two siblings carry; that is unbuilt intent again, since the sibling comment of 2026-10-28 names the risk.

## Measured on our stores (derived from data, live tree, read-only, 2026-12-02)

The built receipt, replayed with `plant_weekly_receipts(..., launch=False)` on the live `data/plants`:
- **2026-11-08:** GREEN (seed 20261101, launched the week before, completed).
- **2026-11-22:** GREEN. No launch on 11-15, and seed 20261108 completed. This is limit (iii).
- **2026-11-29:** AMBER, *"HARNESS DARK — 1 launched run(s) left no complete seed: 20261122; this week's doors/power/leak readings are read from seed 20261108, 21 days old."*
- **2026-12-06:** AMBER, with 20261122 and 20261129 named and the reading 28 days old.

**Simulation leg (planted run):** tests/test_cl1028_plant_harness_dark.py

- The RED plant (the live layout of 11-29) fails on HEAD: the receipt read GREEN *"every one of 192 cells was judged; none raised"*.
- The GREEN twin (last week's launch completed) passes on HEAD and after.
- After the build: 2 passed. `tests/test_health_plant_weekly.py`: 10 passed.

**What the mechanism does that the check does not require (R3):**
- It names EVERY dark seed, not only the newest.
- It ages the reading in days.
- It says in its own words that a launch is asked for and not shown to run.
- It removes the launcher's probable cause, so the darkness can end rather than only be reported.

**Agreement:** the store and the receipt replay agree that the harness has been dark since 20261108, and that the new reading names it on the two weeks it was read GREEN. The research agrees that a child left in a kill-on-close job dies with it. They DISAGREE on the cause: the store shows five weeks of runs that completed without the breakaway flag, so the flag is the probable cause, not a proven one. The 2026-12-06 weekly tier reads it.
