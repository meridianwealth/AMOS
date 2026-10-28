# R-CL434 — the nightly's own scheduled-task result, read so a cut is a finding

*Session adaptive-apex-oneclick-prod-18, 2026-10-28. Cluster F120-NIGHTLY-OVER-ITS-LIMIT, row CL-434, part (C) of the
ruling in ledger addendum 954 (Hussain, "yes"; the hand relayed by amos-assistant, Hussain's "yes" confirmed in this
session). Part (A), the three-hour limit, is Hussain's own elevated act.*

## 1. The gap, named before the build (R3)

The 02:30 health nightly is the Windows task "AMOS Health Checker Nightly". It ran about 1h43m against a PT1H
ExecutionTimeLimit, and the scheduler recorded every night as terminated (0x41306). The Python child finished only
because killing cmd.exe at the limit did not take it down. **Nothing read the task's result**, so a night the
scheduler DOES cut short would end mid-step with no receipt saying so.

## 2. Measurements on our own stores

- **The task now (MEASURED, `Get-ScheduledTask` / `Get-ScheduledTaskInfo`, 2026-10-28 evening):** ExecutionTimeLimit
  **PT3H**, so part (A) is done. LastRunTime 2026-10-28 02:30:01, LastTaskResult 0x41306, NextRunTime 2026-10-29
  02:30:00. The health watcher task runs every five minutes (PT5M) with a PT1H limit, from the working tree.
- **A running task's result (MEASURED):** the AMOS Bridge task, State Running, read LastTaskResult **0x800710E0**
  (an instance was already running), not 0x41301. While a task runs, the field holds its newest START ATTEMPT, never
  the previous run's end.
- **Consequence, measured by construction:** when tonight's nightly writes its report, LastRunTime is tonight's start
  and last night's final result is gone. The scheduler's operational history log is disabled on this machine (CL-434's
  row), so no other record of it exists. A line read only from inside the nightly would read a running state every
  night.
- **Cost (MEASURED):** one PowerShell probe takes 1.55 s, about 0.5% of a five-minute watcher cycle.

## 3. Sources, graded

| Grade | Source | What it says, and what it decides or shapes |
|---|---|---|
| A | Microsoft Learn, "Task Scheduler Error and Success Constants" | SCHED_S_TASK_RUNNING 0x41301 (currently running), SCHED_S_TASK_HAS_NOT_RUN 0x41303, SCHED_S_TASK_TERMINATED 0x41306 (terminated by the user or the limit). **Decides** the names the line prints |
| A | Microsoft Learn, `Get-ScheduledTaskInfo` (ScheduledTasks module) | LastRunTime, LastTaskResult and NextRunTime of a registered task. **Decides** the read: one cmdlet, read-only |
| A | Microsoft Learn, TaskSettings.ExecutionTimeLimit | The limit after which the scheduler stops the task. **Shapes** the line: the limit is printed beside the result, so a run cut at it is named with it |
| C | ServerFault question 47389 (cited by CL-434's row) | **Contrary:** two operating systems disagreed on whether the limit kills child processes. This is why the RESULT, not the run's survival, is the thing to read |

## 4. Reconciling code, vault and research

- **Code:** nothing in `adaptive_apex/`, `scripts/` or `tools/` read a scheduled task's state. `tools/capability_inventory.py` with `--check` found no match for Get-ScheduledTaskInfo. Only `scripts/register_backup_task.ps1` touches the scheduler, to register a task.
- **Vault:** the CL-434 row names `scripts/run_health_checker.py` as the run the task times.
- **The ruling:** a line in the nightly's report reading the task's last run time and last result, which names a
  non-zero result.

**One disagreement, recorded rather than resolved:** read from inside the nightly, as the ruling's words suggest, the
line could never see last night's end (§2). The build therefore RECORDS each completed run between nights, from the
health watcher, and the nightly reads that record. The ruling's intent, that a real cut is named, is met. Its literal
place of reading is not, and this note says so.

## 5. The design, its break test and its simulation

- `adaptive_apex/health/nightly_task.py` (new):
  - `probe` reads the task through PowerShell, read-only.
  - `record` appends one row per completed run to the record under the health data folder's nightly-task subfolder.
    It writes only while the task is idle (a running result is not final), and once per (last run, result).
  - `reading` grades the newest row against the task now: GREEN on 0x0; AMBER on any other result, with 0x41306 named
    as the cut and the limit as the task read it when the run was recorded; AMBER when tonight's start is more than a day after the newest recorded run (the
    watcher missed a night, so a cut could have passed); SKIPPED with nothing recorded (UNMEASURED) or no such task;
    ERROR when the scheduler cannot be asked.
- **Wiring:**
  - The watcher cycle calls `watcher_record`, which never raises.
  - The nightly files `HC.nightly.task_result`, in shadow (H68).
  - The full-assurance report prints the receipt as one line, `NIGHTLY TASK (CL-434)`.
- **Plants (`tests/test_nightly_task.py`, 15 worlds, stubbed scheduler, temporary stores):** a recorded 0x41306 is
  named AMBER with the limit; its twin 0x0 is GREEN and names nothing. Every other non-zero result is named. A running
  task is never recorded, a completed run is recorded once, an unrecorded night is named, nothing recorded reads
  UNMEASURED, and an unreadable scheduler reads ERROR, never a silence.
- **Break test** (six plants, each RED, source restored byte-identical):

  | plant | result |
  |---|---|
  | nothing reads the result (the gap) | 7 failed |
  | a cut at the limit read as clean | 3 failed |
  | only the cut is named, other non-zero results pass | 3 failed |
  | a running task's result recorded | 4 failed |
  | the unrecorded night not named | 1 failed |
  | shadow raises the colour | 1 failed |

## 6. Known gaps

- A run the scheduler never started is not graded: the next-run time is printed only.
- How long a completed run took is not known: the scheduler records the start only. A run that reaches the new PT3H
  limit reads 0x41306 and is named, which is addendum 954's re-opening condition.
- The watcher runs from the working tree, so this reaches it once committed. A release adopt does not gate it.

**Agreement:** the legs agree on the mechanism and disagree on one detail, which the build follows. The graded A
sources give the result codes and the one read-only cmdlet. The measurement shows a running task's result is its newest
start attempt (0x800710E0 measured, where the documentation's 0x41301 would be expected), so the reading must be
recorded while the task is idle. The planted worlds and the break test show the line names the cut, stays silent on
0x0, and fails closed (UNMEASURED or ERROR), never into GREEN.
