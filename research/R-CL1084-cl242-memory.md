# R-CL1084 — mc_cl242_sitting_reach read RED alone on a MemoryError: route and measurement

F118 / CL-1084, session A7, worktree wt-A7, 2026-12-04. Logged by A9 (F257, the CL-990 residue). Landed
at vault 1aba7f35; door lines at 61d926c0 (A9). Measured on ad2a5ab2.

## Route (R4, in order)

The claim, with its file and quote. Vault row CL-1084: the gate *"fails RED with a MemoryError when run
ALONE ... its L3 leg splits the whole ledger (about 11.3 MB) after the same process has already read, copied
and indexed it, so it reads red wherever free memory is under what the run holds"*. The site is
`scripts/mc_cl242_sitting_reach.py` `run_l3`: *"parts = re.split(r"^## Addendum (\d+)", text,
flags=re.M)"*.

1. **Our own data.** A9's solo run (`gate_copy.run` at 46d3b25, slot 2, 2,888 s, rc 1) ended in a traceback
   at line 277 with MemoryError. Two candidates were left unseparated: (a) the split itself; (b) memory the
   process accumulated across legs. Both are measured below. **The step answers: neither holds.**
5. **The store.** The measurement below, and the machine's memory read the same day.

## Differential

- **(a) The split at 11.3 MB.** Measured alone in a fresh process: read 11,316,749 chars at 66 MB RSS;
  `re.split` gives 3,145 parts, RSS 87.6 MB, 0.1 s; the block dict holds 1,554 blocks at 87.8 MB.
  **About 22 MB and 0.1 s: ruled out.**
- **(b) Accumulation across legs.** The whole gate ran under a wrapper that logs RSS and peak working set
  at every `_legs` and `run_l3` call (`research/measure_cl1084_cl242_memory.py`, output beside it): 12 leg
  calls (green plus 11 plants), RSS 64 to 72 MB at every leg end, **peak 233 MB for the whole run**, rc 1
  after 2,433.1 s. There was no MemoryError. **Ruled out: memory does not grow across legs.**
- **(c) The machine ran out of committable memory at that moment.** The machine has 127.4 GB of RAM and a
  138.2 GB commit limit, 57.2 GB of it available when read at the measurement. A Python MemoryError on a
  22 MB allocation therefore means the commit charge was exhausted machine-wide when A9's run made it.
  A9's run shared the machine with three other budgeted gates (the slot lines in A9's record) and every
  session. **Which process held the memory is UNREAD**: no store records the commit charge (R4 (b):
  silence, not an explanation).

## Research (graded)

| Grade | Source | What it says | Scope | Used for |
|---|---|---|---|---|
| B | Python documentation, built-in exception `MemoryError` (the PSF documents its own language; sells nothing; not re-read this session) | raised when an operation runs out of memory, i.e. an allocation the allocator could not satisfy | CPython | an allocation failed; it says nothing of which process exhausted what |
| B | Microsoft, Windows memory management: commit charge and commit limit (Microsoft sells Windows; documents its own OS; not re-read this session) | a private allocation fails when the system commit charge reaches the commit limit (RAM plus page files), whatever the allocating process holds | Windows | (c): a 22 MB allocation fails only when the machine's commit is exhausted; here the limit is 138.2 GB |
| B (argues the other way) | Microsoft, Job objects, `JOBOBJECT_EXTENDED_LIMIT_INFORMATION.ProcessMemoryLimit` (same seller) | a process inside a job with a memory limit fails its allocations at that limit, with the machine far from full | Windows jobs | the alternative to (c): checked, no code under `adaptive_apex/`, `scripts/` or `tools/` sets a job or process memory limit (no `ProcessMemoryLimit`, `JobMemoryLimit`, `SetInformationJobObject`, `setrlimit`) |

**Agreement:** the code (the split is 22 MB), our measurement (peak 233 MB across 12 legs) and the machine
reading (a 138 GB commit limit) agree that the gate is not the memory consumer. They disagree with the
row's mechanism, which is the finding: the row's claim that the run holds what free memory falls under
does not survive.

## What the gate's red is, then

The gate reads RED on its own check whether or not memory runs out. In this run, L3 `no_item_lost` is
False: the shipped reader no longer queues ADD-612, ADD-664, ADD-766, ADD-945 and ADD-1515 (ADD-1060 is
`RULED_HELD`). Every plant reads RED. That red is **CL-1007** (F35, session A2): routed in ledger
addendum 1636 to `_LEDGER_PROVISIONAL_CUE` matching "not self-resolved", and asked as R-CL1007-1. Not mine,
and not re-opened here.

Timing, alone on a loaded machine: 2,433.1 s against the 3,065 s budget (`release_gates.GATE_BUDGETS_S`,
three times 1,021.4 s recorded 2026-10-28). That is inside the budget at 79 %, and grown 2.4x, by the
growth seen on every gate in R-CL990-1. Two calls dominate: the first `run_l3` (1,093 s: the pre-fold
reader and the whole-text reference `full(n)` over every addendum), and the `filed_under_retires` plant
(983 s: the old reader's whole-text scan per addendum).

## Gap (R3) — what is and is not missing

- **Not missing:** a memory cure for the gate. There is nothing to cure: the split is 22 MB, and the run
  peaks at 233 MB.
- **A candidate, not built:** `release_gates.read_run` reads any non-zero rc as RED, so a run that died on
  an exhausted machine is counted as a code red. Reading a traceback that ends in MemoryError as a
  non-verdict (ERROR, failing as TIMEOUT does, attributed to the environment) is a design choice. The
  same traceback would also hide a real leak in a gate, which would then read ERROR, not RED. It rests on
  one event whose cause is unread. Per R3 ("where a build does not move the verdict, that is the
  finding"), it is not built on one event: the gate is RED by CL-1007 either way. It is proposed to
  amos-assistant as a four-step question, to be taken only if MemoryError reds recur.

## Simulation leg

**Simulation leg:** scripts/mc_cl242_sitting_reach.py

The gate itself (it carries an R24 literal), run whole at n 400 on fixed and fresh seeds under the
memory wrapper, with its record sent to a scratch path. No figure moves, so no new simulation is owed.

## Classification

Research and measurement only. No code changed. Nothing in a decision path moves.

## Recommendation

CL-1084: **close as measured, not a gate defect** (dated disposition 2026-12-04). The gate's memory is
bounded at 233 MB peak. The MemoryError was a machine-wide exhaustion, cause unread. The gate's standing
red is CL-1007's. The harness-reading candidate goes to amos-assistant.

*Dated note, 2026-12-04 (session A7):* **CLOSED as measured**, on amos-assistant's agreement ("Close
CL-1084 as measured. Don't take the read_run design question now; take it only if MemoryError reds
recur"). amos-assistant offered a lead for the record: its audit sealed-suite runs (the full hermetic lane,
parallel workers) ran 18:13-19:28Z and 19:29-20:30Z today, and A15 saw a numpy MemoryError under machine
memory pressure earlier. **Matched against A9's record** (`C:/Users/info/a9_f257_handover/solo_990.out`):
- the cl242 slot-wait lines name holders from 15:02:39Z at the latest, so its wait began after then;
- the next gate in the same serial run (cl404) waited on holders from 16:02:08Z;
- cl242 therefore ran about 15:15-16:05Z (a slot wait of about 1,674 s, then 2,888 s of run), and its
  MemoryError came near 16:00Z.

That is **before the audit runs, so they do not explain it**. A15's numpy MemoryError is not dated here.
The cause of the exhaustion stays UNREAD (R4 (b)).
