# CL-1419: HC-REACH's "what runs" omits two of the three scheduled processes

Cluster F20-HEALTH-ESTATE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-11.

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1419: *"HC-REACH's "what runs" is the daemon's LOOPS plus
the nightly only; the two other scheduled processes (the Health Watcher every 5 min and the nightly backup) are
not in it ... while the store-write census now reads all three from scripts/*.cmd: two owners of the scheduled
population disagree"*.

Step 2, the failing thing's own docstring, `adaptive_apex/health/reach.py`: *"A script run by hand or by a
scheduled task other than the nightly is not "what runs" here, so a module only such a script uses reads
unreached."* The limit is declared. Step 3, its scope: the limit names "a scheduled task other than the
nightly" as outside what runs. The second owner, `adaptive_apex/governance/store_write_census.py`
`scheduled_scripts`, says *"the SCHEDULED processes, read from the code, beside the daemon's `LOOPS`"* and
returns three. Clause (a): a contradiction between two owners IS the finding. Clause (c) also applies: a
declared limit explains why no reading exists for watcher-only code. It does not make that reading correct.

## Differential

- **D1, the population is incomplete.** HC-REACH's roots lack the watcher and the backup. This predicts that a
  module only they reach reads UNREACHED. The plant below shows it on HEAD.
- **D2, the population is complete in effect.** Everything the watcher and backup reach is reached by a loop
  anyway. This predicts no change today when the roots are added. Measured below: true today (0 entries
  move), so the defect is latent, not a wrong grade on the live census.

Both hold: D2 says why nobody saw it, and D1 says why it is a defect anyway. The first watcher-only module
would read dead, and so would every script of a new `.cmd`.

## Gap

What is missing is one source for "the scheduled population" read by both censuses. What the system does today:
HC-REACH's roots are `daemon_manager.LOOPS` plus one hard-coded constant (`NIGHTLY`). A module or function only
the watcher or the backup reaches would be listed unreached or uncalled. A new scheduled `.cmd` is missed with
no one told.

## Classification

Health check only. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only rewrite,
external send or new number.

## Pre-mortem

Assume this failed in a month.
1. A `.cmd` that runs a one-off maintenance script makes that script a root, and its closure hides dead code.
   Answered: a `.cmd` under `scripts/` is a scheduled task's action by the census's own definition, and the
   census's LIMIT is carried: whether a `.cmd` is REGISTERED with the scheduler is live state, not code.
2. A remarked-out line is read as a root. Answered: the census skips `rem` and `::` lines, and the twin pins it.
3. The two readers drift again. Answered: HC-REACH now calls the census's reader rather than copying it, and a
   test asserts that one population is a subset of the other on the live tree.

## Own measurement (derived from data, live tree, 2026-12-11)

`reach.survey` on the tree at a99daa8a, the shipped roots against the roots plus `scheduled_scripts`:
- 863 modules
- unreached 123 -> 123
- uncalled 330 -> 330
- public defs in reached modules 6,461 -> 6,468 (seven more defs counted, all used)
- 0 entries leave either list

The roots added are `scripts/run_health_watcher.py` and `scripts/run_backup.py`; `run_health_checker.py` was
already the nightly.

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | Salis et al. (2021), "PyCG: Practical Call Graph Generation in Python", ICSE 2021 | (paraphrase, carried from reach.py's own docstring, not re-fetched) static Python call graphs reach about 70% recall | a static census is only as good as its roots: a root it does not know is a whole closure it cannot see |
| B | store_write_census docstring, our own (nothing sold) | "WHY BESIDE `LOOPS`, NOT IN IT: `loop_scripts` also feeds the cache and store READ censuses ... so a non-daemon added there would move five consumers at once" | argues against the other fix (adding the scheduled scripts to `LOOPS`) |

The source arguing the other way is the second row: widening `LOOPS` itself would fix this and move five other
consumers. It is why the fix reads the census's reader beside `LOOPS` and does not edit `LOOPS`.

## Simulation

None owed: no figure, threshold or policy moves.

**Simulation leg (planted run):** tests/test_cl1419_reach_scheduled.py

## Reconciliation

- Code: two readers of one population, and they disagree.
- Vault: the row, and CL-1104's ruled reader (R-CL1104-1, PROVISIONAL).
- Research: a census is bounded by its roots.

The code is behind its own newer reader.

**Agreement:** all three legs agree that the scheduled population has one owner, `scheduled_scripts`. They
disagree only on whether the defect bites today: the measurement says it does not (0 entries move), the code
says it would for the first watcher-only module, and both are recorded.

## Plants (run on HEAD and seen to fail)

`tests/test_cl1419_reach_scheduled.py`:
- On HEAD: 2 failed, 1 passed. The plant read `watch_only` as unreached, and the live-tree agreement failed.
- With the build: 3 passed. The GREEN twin passes both ways: a remarked `.cmd` and a `tools/` script stay
  outside what runs.
- `tests/test_health_reach.py` is unchanged: 11 collected, 11 passed, before and after.
