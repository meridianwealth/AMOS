# CL-1175: the weekly sealed-plant harness made no seed after 2026-11-08, and said nothing

Cluster F20-HEALTH-ESTATE, engineering row (no ruling). Session A10, worktree wt-A10, 2026-12-10. CL-1028
(FIXED 2026-12-02, build f2a6c950) aged the reading and added CREATE_BREAKAWAY_FROM_JOB to the launch as
the PROBABLE cause; this row says the first launch after it was dark again. This note measures the cause.

## Route (R4, with file and quote)

The defect claim, vault `05-build/open-items.md`, CL-1175: *"The weekly sealed-plant harness still produces
no seed after CL-1028's fix: the 2026-12-06 launch left `data/plants/run_20261206.log` at 0 bytes"*. Step 2,
the docstring, `adaptive_apex/health/plant_weekly.py` `launch_harness`: *"Start the three phases detached
(one shell, sequential), logging to data/plants/run_<seed>.log."* Step 3, its provenance: CL-1028's own
comment, *"The probable cause, not a proven one: research/R-CL1028-plant-harness-dark.md."* Step 5, the
stores (below): the log promised by the docstring is empty on EVERY run, good or bad, so the store records
nothing about why. Clause (c): a declared "probable cause" explains the absence of a measurement, never the
value; the cause was still unmeasured.

## Differential

- **H1, the run is killed with the nightly's job** (CL-1028's reading). Predicts: the child starts and dies
  when the nightly exits. Against it: on 2026-11-08 the harness outlived the nightly (launched 03:40, nightly
  ended by 03:46, verdicts written 05:03); and `data/health/nightly_task/task_results.jsonl` shows the
  2026-11-22, 11-29 and 12-06 nightlies `completed (0x0)`, not ended at their limit.
- **H2, the launch never starts.** Against it: every receipt reads `fresh seed N launched: yes` (`Popen`
  returned), and a detached child writing its own file runs (measured below).
- **H3, the child starts and fails at once, and the failure is invisible.** Predicts: no manifest, not even
  the one `generate` writes within seconds (11-08: manifest in the launch minute). Measured: true.

## Gap

What is missing: (1) `scripts/plant_strategies.py` runs by path: since 2026-11-18 its first package import
sits above its own `sys.path` insert, so it raises `ModuleNotFoundError: No module named 'adaptive_apex'`
before doing anything; (2) a launch log that records anything: a DETACHED_PROCESS child writes nothing to a
handle the launcher redirects, so the import error, every week, left a 0-byte file. What the system does
today: launches a script that cannot import, records "launched: yes", and ages the 2026-11-08 seed.

## Classification

Health harness plumbing. No money, venue order, universe, compliance, s51 or s46.3 amendment, append-only
rewrite or external send. No new number. Health-checker upgrades need no ruling (F20 note).

## Pre-mortem

Assume this failed in a month. (1) Another script import moved above the path insert: answered by a census
test held at zero over every `scripts/*.py`. (2) The runner's own import broke: it is stdlib only and run by
path, and its first act is a "started" line, so a log without it means the runner never ran. (3) The phases
open console windows on the desktop at 03:30: `CREATE_NO_WINDOW` on each phase. (4) The runner dies with the
nightly: it keeps CL-1028's flags; and its log now says how far it got.

## Own measurement (derived from data and from runs, 2026-12-10 ~22:30Z)

- `data/plants`: run logs of the GOOD runs 2026-10-25, 11-01 and 11-08 are 0 bytes too, so the row's
  "0 bytes" does not separate good from bad. What separates them: 11-08 wrote `manifest_20261108.json` in the
  launch minute; 11-22, 11-29 and 12-06 wrote no file at all.
- `git log -- scripts/plant_strategies.py`: 5842831b (2026-11-18, F199 / CL-851) added
  `from adaptive_apex.research.stepping_view import StepView` at module top, above the path insert;
  afb6ac14 (2026-11-19) added `open_append` beside it.
- Run in this worktree: `py -3.14 scripts/plant_strategies.py generate --seed 99990101` exits 1 with
  `ModuleNotFoundError: No module named 'adaptive_apex'`.
- `launch_harness` into a scratch log dir with the HEAD script: `ret None`, log 0 bytes. The same `Popen`
  with `shell=True` and a redirected handle: flags 0 captured the child's output; DETACHED_PROCESS (alone, or
  with the group and breakaway flags) captured nothing, even `print(11)`; a redirection inside the `cmd /c`
  line captured nothing; a detached child writing a file it opened itself wrote it (`ran.txt`).
- The census over `scripts/*.py`: one script imports the package at top level above its path insert,
  `scripts/plant_strategies.py` (lines 75 and 78).

## Sources (graded)

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| B | Python documentation, `sys.path` (https://docs.python.org/3/library/sys.html#sys.path); the language's own reference, nothing sold | "python script.py: prepend the script's directory." | Run by path, `scripts/` is on the path and the repo root is not, until the script inserts it |
| B | Microsoft, Process Creation Flags (https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags); the vendor's own API reference | DETACHED_PROCESS: "For console processes, the new process does not inherit its parent's console (the default)." | A detached console child has no console; our measurement is that its redirected output is lost, which the page does not state: carried as OUR measurement, not the page's claim |

Both quoted from the pages as I know them, not re-fetched in this run.

## Simulation

None owed: no figure, threshold or policy moves.

**Simulation leg (planted run):** tests/test_cl1175_plant_launch.py

## Reconciliation

Code: the import order and the launch's output path, as measured. Vault: CL-1028 recorded a probable cause and
built on it; CL-1175 recorded that it did not cure. Research: a script's own directory, not the repo, is on
the path. The disagreement is between CL-1028's "probable cause" and the store: the 11-08 run outlived the
nightly, which H1 cannot explain, and the empty log was never evidence of anything, because it was empty on
good runs too. The cause sat in a store nobody could read.

**Agreement:** the run, the git history and the census agree on the cause (an import above the path insert
since 2026-11-18); the launch experiments and the 11-08 store agree the log was blind on every run. They
disagree with CL-1028's probable cause, which is the finding; its breakaway flag is kept (harmless, and the
run must outlive the nightly).

## Plants (run on HEAD and seen to fail)

`tests/test_cl1175_plant_launch.py`: the script run by path must import (RED on HEAD); no script may import
the package above its own path insert (RED on HEAD: `scripts/plant_strategies.py`); a failing fake harness
launched detached must name its failure in its own log (RED on HEAD: empty); GREEN twin, a healthy fake
harness runs generate, judge and the leak judge in order and says DONE (also red on HEAD, whose log is
empty). HEAD: 4 failed; build: 4 passed.

## What this does not do

It does not re-run the missed seeds or backfill 2026-11-15 to 12-06: the next Sunday's nightly launches seed
20261213 through the fixed path. Whether to launch one sooner, by hand on the live tree, is an act on the
live stores and is left as a leftover.
