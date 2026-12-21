# R-CL1475 — a budget table moved the nightly's store-write census: 21 "new" in-place sites, no write code changed (F98, session A8)

Session A8, 2026-12-21, tree f6b073f4 (wt-A8, synced). Cluster F98-IN-PLACE-STORE-WRITES, row CL-1475 (logged through the door; the backlog row is CL-1418).

## Route (R4)

**The defect claim, with its file and quote.** `tests/test_cl1104_scheduled_store_writes.py`
`test_no_scheduled_process_gains_an_in_place_write` is RED on every close since 2026-12-18
(close runs F94-20261130T175106Z-371-run1.txt at HEAD 26d5ab34, F120-20261203T102632Z-442-run1.txt at
HEAD b9d6feca: *"a scheduled process (scripts/*.cmd) gained a store write in place or an append of one
record in several writes"*). Amos-assistant's report: about 25 closes held.

1. **Our own data.** Census run on this tree (`C.census(REPO, loops=C.scheduled_scripts(REPO))`):
   21 keys over BACKLOG, 0 stale. The same census on 43ba58c9 (wt-A8 before sync) read 0 new, so the
   cause lies between the two.
2. **The failing thing's own docstring.** `store_write_census` module docstring, item 1: *"The
   walker's own subprocess leg counts ANY string naming a script ... wrong for a census: measured
   2026-10-20, it puts all 837 tracked modules under three loops because
   `adaptive_apex/governance/gate_report.py` lists every gate as data."* The census was built to NOT
   read a list of gates as launches.
3. **Provenance and its scope.** BACKLOG was *"Recorded 2026-12-11 on the tree at 1fbc6563"*. None of
   the 21 new sites' files changed since 2026-12-10 (`git log --since=2026-12-10` on all eleven files:
   empty).
4. **Who consumes.** The 21 sites are reached by `run_health_checker_nightly` only, every one
   through `adaptive_apex/governance/release_gates.py` (launch map of the census: `mc_cl368`,
   `mc_cl482`, `mc_cl486`, `mc_cl594_cl605`, `mc_f151`, `mc_f45`, `mc_f48`, `mc_f50`, `mc_s28f`
   `<- release_gates.py`), and `runtime/pipeline.py` via `mc_cl226_inflight_poll.py:74`
   `import mc_f23_testing_engine` -> `mc_f23_testing_engine.py:55` `from adaptive_apex.runtime.live_bot
   import LiveBot` -> `live_bot.py:31` `from adaptive_apex.runtime.pipeline import RuntimePipeline`.
5. **The store of what happened.** `git log 6bc024d4` on `release_gates.py`: 1ac4c1d0 (A4,
   2026-12-18 20:37, F118 / CL-1093) *"addendum 984's three-times budget applied to the 22 gates"*:
   22 entries added to `GATE_BUDGETS_S`, including `"scripts/mc_cl226_inflight_poll.py": 12300`.

**Answered at step 5.** `launched_scripts` follows a Name a spawning function reads
(`run_gates` reads `GATE_BUDGETS_S` at `release_gates.py:714`, `budget = GATE_BUDGETS_S.get(g, timeout)`)
and counts every string inside it. A budget table is a table of NAMES; the census read it as argv.

## Check what exists (S3)

`tools/capability_inventory.py --check` was not needed for a new capability: the fix is inside the
one census (`store_write_census.launched_scripts`). The other reach walker, `import_closure.closure`,
is the change-watch leg the census docstring already rejects for this use. No second census exists.

## Own measurement (drill step 10) — measured on this tree, f6b073f4

Derived from data, `scripts`-free: `C.census` run twice in one process, the shipped
`launched_scripts` and the prototype (`_walk_launch`), over both populations.

| population | rule | findings | over BACKLOG | stale BACKLOG keys | files in reach |
|---|---|---|---|---|---|
| scheduled (3 .cmd) | shipped | 108 | 21 | 0 | nightly 800 |
| scheduled | numeric-table skip | 25 | 0 | 60 | nightly 667 |
| daemon LOOPS (15) | shipped | 0 | — | — | — |
| daemon LOOPS | numeric-table skip | 0 | — | — | identical reach and launches, every loop |

The nightly loses 40+ launched gates, every one a `GATE_BUDGETS_S` key; it gains none. The watcher
and the backup are unchanged.

## Differential (drill step 4)

- **G1 (taken): the census's reach is defined by an incidental table.** Evidence for: zero write-code
  change; the only change is 22 dictionary keys; every new site sits under a budget-table gate.
- **G2: real new torn-write routes into the nightly.** Evidence against: none of the 11 files changed;
  the release gate could already run any gate `select` picks (`gate_release`, `release_gates.py`), so the
  nightly's true gate population did not change on 2026-12-18 either. Only the census's reading did.
- **G3: the BACKLOG should have held every gate from the start (sound over-approximation).** The true
  population is every `scripts/mc_*.py` the selector can pick, at run time. That is a different census
  (dynamic), and it would land hundreds of rows of gate scratch under a "store" heading. Rejected below.

## Gap (R3)

**Missing:** a launch rule that tells a table of script names (a budget, a count) from an argv.
**Today in its absence:** any edit to `GATE_BUDGETS_S` moves the nightly's census reach. Adding a budget
REDs every close in the estate (2026-12-18 to now). Removing one silently drops sites from the BACKLOG
as "fixed" when nothing was fixed (`test_the_backlog_only_shrinks` would then demand the entry be
lowered). The census's reach drifts with something that is not a launch.
**What the mechanism does that the check does not require:** it makes EVERY census consumer of
`launched_scripts` (`loop_reach`, the read censuses, `suite_time`'s loop reach, `health/reach.py`)
immune to a numbers table, not just this one test. It also stops the backlog being "shrunk" by a
budget deletion.

## Classification (drill step 6)

Engineering. No money, venue order, universe, compliance, §51 / §46.3 amendment, external send or
new number in a decision path. The BACKLOG shrink is the test's own declared route (*"lower or remove
its entry in the same commit"*); nothing is ADDED to BACKLOG.

## Pre-mortem (drill step 7)

*Assume this failed in a month. Why?*
1. A real launch table keyed by script with a NUMERIC value (e.g. a priority map that a spawner then
   runs every key of) is now skipped. Mitigation: the census's stated limit already says static reach
   is approximate; such a table today exists only as budgets (`GATE_BUDGETS_S`,
   `PROVISIONAL_BUDGETS_S`; checked by the blast: every lost launch is a budget key). The twin
   tests pin that text-valued tables are still read.
2. Someone reads the shrink as "60 torn writes fixed". They were never in the nightly's static reach
   by any launch; the BACKLOG comment and this note say so.
3. The nightly's gate processes are out of the census. They were only ever partly in it (whichever
   gates owned a budget); they run inside the candidate release under `repo_watch` (CL-358), stated
   as the limit in `_walk_launch`'s docstring.

## Research, graded (drill step 8)

| grade | source | finding | scope |
|---|---|---|---|
| A | Livshits, Sridharan, Smaragdakis et al., "In Defense of Soundiness: A Manifesto", CACM 58(2), 2015 | practical static analyses are unsound by design on dynamic features; the defensible practice is to state which features are not modelled | a census over Python AST is such an analysis; dynamic dispatch of gates by run-time `select` is exactly an unmodelled feature |
| D | the census's own docstring (2026-10-20 measurement, gate_report lists) | treating every script-name string as a launch put all 837 modules under three loops | same tree, same walker |
| A | argues the other way: soundness-first analysis (the over-approximation the census docstring calls its "stated direction") | a census that can miss a write is worse than one that over-reports | answered: the skipped entries were never launches by the census's own argv rule; the over-reach that remains is text-valued tables, kept |

Decide on A: state the unmodelled feature (run-time gate selection) rather than approximate it by a
table that is not about launches.

## Reconciliation (drill step 9)

- **Code** (what runs): `run_gates` launches `selection["gates"]`, computed at run time by `select`; the
  budget table only sets a timeout.
- **Vault** (what was ruled): CL-1104's row says the census covers *"the scheduled processes read from
  scripts/*.cmd"*; CL-1418 records *"89 sites ... the nightly's 84 (most inside the scripts/mc_*.py
  gates it launches)"*. CL-1418 itself notes *"Not measured: which of the nightly's 84 are private gate
  scratch"*.
- **Research**: state the unmodelled dynamic feature.
- **Disagreement, and why:** the vault row describes the 84 as "gates it launches". That is an
  assumption the code does not support, since the census reached those gates only through the budget
  table. It is a stale reading, not a ruling: no ruling fixed the census's reach to the budget table.

## Simulation leg (drill step 13)

**Simulation leg (planted run):** tests/test_cl1104_budget_table_not_a_launch.py

No figure, threshold or policy moves: the change is a parse rule in a census. The "simulation" is the
four-census blast above (shipped vs new rule, both populations), plus plants: 2 RED plants (budget
table; table of number tuples) failed on HEAD f6b073f4, 4 GREEN twins (argv constant, dict of argvs,
text-valued table, literal path in the spawning function) passed on HEAD. Both are re-run after the
build in the proof.

## Break-test (drill step 14)

reused holdout: n/a (no fitted figure). Hindsight labels: n/a. Small N per cell: the blast is the
whole population, not a sample. Uncounted trials: one prototype, one rule. Cost differences: none.
A settled ruling it re-opens: R-CL1104-1 (PROVISIONAL) chose WHICH processes are censused (the .cmd
population); this does not touch that choice, only what counts as a launch inside one. An existing
module it duplicates: none; it changes the one walker in place.

**Agreement:** the code (budget table read as launches; gates launched by run-time `select`), the
vault (CL-1104's population unchanged; CL-1418's "gates it launches" is the stale reading) and the
research (declare the unmodelled dynamic feature) agree on G1. The one disagreement is the vault's
description of the 84, explained above as a stale reading, not a contradiction of owners.
