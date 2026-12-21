# R-CL1418 — the scheduled processes' 25 recorded in-place store writes: eight moved to the durable writer, seventeen declared, and STALE made to mean "the site is gone" (F98, session A8)

Session A8, 2026-12-21, tree 1c5c10c1 (wt-A8, synced; claim taken at 56cdfcd1). Cluster
F98-IN-PLACE-STORE-WRITES, row CL-1418. The companion note for the census-reach fix that came first
(CL-1475) is `research/R-CL1418-budget-table-reach.md`. Read it for the reach rule. This note covers the sites.

## Route (R4)

**The defect claim, with its file and quote.** The vault row CL-1418 (`05-build/open-items.md`):
*"The three SCHEDULED processes (Health Watcher every 5 min, nightly health checker, nightly backup)
reach 89 undeclared in-place or multi-write-append sites ... Each site truncates then fills its file;
a kill between the two ... leaves the file EMPTY or TORN."* The recorded debt is
`tests/test_cl1104_scheduled_store_writes.py` `BACKLOG`, 25 keys at 898dc7b1.

1. **Our own data.** `C.census(REPO, loops=C.scheduled_scripts(REPO))` on 1c5c10c1: 25 findings,
   exactly the 25 BACKLOG keys. 24 are reached by the nightly only. `backup._put`, `store_restore_drill` and
   `scratch.make_root` are reached by all three processes.
2. **The failing thing's own docstring.** `store_write_census` item 3: a site is a finding *"unless it
   is TEMP ... or DECLARED"*, with *"A declaration whose site is gone is STALE"*. The census already
   holds the route for private writes. Nobody had applied it to the scheduled population.
3. **Provenance and its scope.** BACKLOG's comment: *"a recorded debt ... not a declaration that the
   sites are safe: fixing them is that row's build."* Each site's safety was unmeasured, so the record
   places no bound on it either way (clause (c)).
4. **Who consumes.** Each site was traced to its target and its readers. The full table is below.
5. **The store of what happened.** Not needed: steps 1 to 4 answered per site.

**Answered at step 4**, site by site.

## Check what exists (S3)

The writer already exists: `adaptive_apex/runtime/durable_replace.py` (`write_text`, `write_bytes`,
`write_json`, `write_texts`). The declaration route already exists too: `store_write_census.DECLARED_SITES`.
Nothing new was built for either. `write_json` takes no `sort_keys` (its `**kw` goes to `replace`).
The sites that sort keys therefore build their bytes with `json.dumps` and call `write_text`. Those
are the same bytes `json.dump` wrote, pinned by the twins.

## Own measurement (drill step 10): the site table, measured on this tree (1c5c10c1)

Each site's target was traced to its caller in code. Derived from data: the census rows above, plus
a grep of each function's callers.

| site | target, traced | reader | disposition |
|---|---|---|---|
| `health/checkers/grounded.py` `HaltBoard.halt`, `lift` | `data/health/<halt board>` | the emitting loop's gate (`is_halted` -> `_load` -> `json.load`); a torn board raises there | **durable** |
| `health/harmony_nightly.py` `save_joints` | `data/health/<joints>` | `load_joints` next night (`json.load`) | **durable** |
| `health/backfill.py` `backfill` (chart, marker) | `ctx._chart_path`, the backfill marker | the chart history, and the marker that makes backfill idempotent | **durable** |
| `health/crew_page.py` `render_crew_page` | the crew page under `out_root` | Hussain, in a browser | **durable** |
| `governance/verify_record.py`, `refetch_record.py` `write_record` | `research/<note>.verify.json`, `.refetch.json` | `ask_readiness`, `handoff_check` (`record_faults`, `run_faults`) | **durable** |
| `governance/release.py` `export` (MANIFEST, STAMP) | a release folder `export` itself creates (it refuses an existing `dest`); the scheduled processes reach it only through `sealed_suite.run`, under its mkdtemp work folder | on the scheduled path, that sealed run only | ONE_SHOT (see the leftover below) |
| `governance/backup.py` `_put` | `<stamp>.partial/...` | none until `os.replace(part, final)`, after re-hashing | PRIVATE |
| `governance/backup.py` `store_restore_drill` | the drill's scratch | the drill itself | PRIVATE |
| `governance/handoff_check.py` `_own_head_copy` | a fresh `_handoff_head__<pid>_<n>__` name, mode `x` | this close's pytest | ONE_SHOT |
| `governance/pytest_launch.py` `selection_args` | `<lane dir>/selection.txt` (mkdtemp, `handoff_check.py:433`, `sealed_suite.py:290`) | that run's pytest | PRIVATE |
| `governance/record_shield.py` `_scratch_copy` | the shield's scratch | the shielded run | PRIVATE |
| `governance/scratch.py` `make_root` | owner file in a fresh `mkdtemp` | this module's sweep | PRIVATE |
| `governance/sealed_suite.py` `run` | `<work>/<guard>/sitecustomize.py` (mkdtemp work) | that run's pytest | PRIVATE |
| `governance/suite_compare.py` two plugins | `tempfile.mkdtemp(prefix="suite_net_guard_")` (`suite_compare.py:247`), removed at :287 | the compare's two runs | PRIVATE |
| `governance/suite_lanes.py` `write_report` | where `AMOS_SUITE_LANE_REPORT` points (the sealed run's work folder) | `sealed_suite.run` | PRIVATE |
| `health/machine_probe.py` `run` | probe files in its tmpdir, removed in the same call | itself | PRIVATE |
| `health/self_test.py` `world` | `tmp_root` = `TemporaryDirectory("health_selftest_")` (`run_health_checker.py:401`) | the drill | COPY |
| `runtime/kill_trial.py` `_seed` (x2), `arm_door` | the gate's `mkdtemp` (`mc_f98_store_writes.py:106`, `mc_cl351_cache_pair_journal.py:179,186`) | the trial | COPY |

Eight sites are durable and seventeen are declared. That covers all 25.

**Changed at the commit route, and why.** `release.export` was first moved to the durable writer too. `tools/safe_commit.py` then refused it, because `gate_report.NON_RECORD_SITES` declares release.py's two `open` lines by their text, so new lines are a new `record_writers` finding. Declaring them there needs `gate_report.py`, which A7 holds (the claim YIELDED). On the scheduled path the export is write-once into a mkdtemp folder, so ONE_SHOT is true there. The kill-safe stamp for a real `tools/release.py build` (a person's command, where a kill would skip the `except BaseException` cleanup and could leave a torn stamp in `<releases>/<id>`) is a LEFTOVER of this row. It needs `gate_report.NON_RECORD_SITES` and `release.export` changed together, and the diff is kept.

**A second measurement, made during the build:** the daemon census (`C.census(REPO)`, the 15
LOOPS) read all 15 new declaration keys as **stale**. Its stale rule was "declared but not matched by
a site THIS population reaches". A site that only the nightly reaches could therefore not be declared
in either census.

## Differential (drill step 4)

- **G1 (taken): the debt is two different things filed under one heading.** Some sites are live
  stores with readers, so they need the writer. The rest are private scratch, so they need only the
  declaration the census already provides. Evidence: the table above, with each target traced.
- **G2: all 25 need the durable writer.** Rejected. A durable write of a file in a fresh mkdtemp
  that nothing else reads protects no reader. It costs a rename and a directory flush per write, and
  it would hide the census's own distinction between a store and scratch. `kill_trial._seed` also
  *must* write in place: it seeds the store the kill trial then measures.
- **G3: the census population rule (stale per population) is wrong, not the declarations.** This
  is confirmed as a second gap (below): STALE is documented as *"site is gone"* and implemented as
  *"not reached here"*.

## Gap (R3)

**Missing:** (1) kill-safe writes for the eight live stores the scheduled processes rewrite. (2) A
stale rule that does not depend on which population runs the census.
**Today in its absence:** a nightly killed at its task limit, or a power loss, can tear the
emitter halt board. The emitting loop's gate then raises on `json.load` instead of answering. It can
also tear the joint store, the chart history, the backfill marker, a verify or re-fetch record that
`ask_readiness` reads. Separately, a private site reached only by a scheduled
process cannot be declared, because the daemon census calls the declaration stale.
**What the mechanism does that the check does not require:** the check (`BACKLOG` may only shrink)
would go green with twenty-five declarations. The build instead makes every
store with a reader survive a kill, which the plants prove by tearing a write. It also makes
`DECLARED_SITES` one list shared by every census population, present and future (CL-1104's
population is read from `scripts/*.cmd`, so a fourth scheduled task can join).

## Classification (drill step 6)

Engineering. It involves no money, venue order, universe, compliance, §51 / §46.3 amendment,
append-only rewrite, external send, or new number in a decision path. The writes produce byte-identical
files (pinned by the twins). `BACKLOG` only shrinks, which is the test's own route, and nothing is added.

## Pre-mortem (drill step 7)

*Assume this failed in a month. Why?*
1. **A declared PRIVATE site becomes a store**, for example when a caller later passes a live path to
   `suite_lanes.write_report`. Mitigation: each declaration names the caller that makes it private.
   A changed line goes stale (the twin pins that). A new caller is not caught, which is the census's
   stated static limit.
2. **The durable rename is refused by a reader holding the file** (Windows sharing). `write_text`
   retries for about 311 ms, then raises `ReplaceRefused`. For the halt board a raise means the halt
   is not recorded, where before the board was written in place. Accepted: the nightly
   records a failed halt as a failure. The kill-switch fallback (`if_refused="in_place"`, R-F98-2) is for
   a writer whose failure is worse than a tear. A health halt board is read every pass, so a tear is
   the worse outcome here.
3. **The stale rule now passes a declaration that no population reaches** (dead code that still has the
   line). This is accepted and stated: a declaration of an unreached, still-present site is harmless
   (it excuses nothing that runs). The old rule could not tell "unreached" from "gone" either. It
   called both stale.
4. **The release export stays in place.** A kill inside a real `tools/release.py build` can still
   leave a torn stamp. This is a stated leftover (above), not something this build fixes.

## Research, graded (drill step 8)

| grade | source | finding | scope |
|---|---|---|---|
| A | Pillai et al., "All File Systems Are Not Created Equal: On the Complexity of Crafting Crash-Consistent Applications", OSDI 2014 | in-place overwrite is not atomic on any studied file system; write-temp, fsync, rename is the portable crash-consistent update | the eight stores; this is the reason `durable_replace` exists (its docstring cites the same shape) |
| A | Microsoft, MS-FSA 2.1.5.14.11 (cited in `durable_replace`'s docstring) | a rename onto a file with an open handle fails, so a reader can refuse the writer | pre-mortem 2: why a bounded retry and a raise, not a silent in-place fallback |
| D | `scripts/mc_f98_store_writes.py` with `adaptive_apex/runtime/kill_trial.py` (the estate's own kill trial for F98) | kills timed inside the writer's measured window, in place vs through the durable writer | the writer used here, unchanged; this build does not re-run it |
| E (the contrary case, chosen a priori) | no external source: the argument against moving every site | atomicity protects a READER; a file in a fresh mkdtemp whose only reader is the writing run has none to protect, and `kill_trial._seed` must write in place to seed the store its trial measures | the seventeen declared sites; each declaration names the caller that makes it private |

Decide on A: rename-into-place for files with a reader, and declare files without one.

## Reconciliation (drill step 9)

- **Code** (what runs): the census and its declaration route exist. `durable_replace` exists.
  The eight stores used plain `open("w")`.
- **Vault** (what was ruled): CL-1418 names *"the watcher's own state file and heartbeat"* and
  *"the nightly's 84 (most inside the scripts/mc_*.py gates)"*. **Disagreement, and why:** both are
  stale readings, not contradictions. The watcher's two sites were fixed by A10 at 52c98704 and
  struck at 32c580ed. The "84 inside gates" were reached only through the budget table
  (CL-1475, 23ba363d). After both, the true backlog was these 25.
- **Research**: rename for files with readers, and declare files without readers. This agrees with the code's own
  route.

## Simulation leg (drill step 13)

**Simulation leg (planted run):** tests/test_cl1418_scheduled_writes_kill_safe.py

No figure, threshold or policy moves, so there is no Monte Carlo. The planted run is a tear at the JSON encoder:
`JSONEncoder.iterencode` yields half its chunks, then raises, as a kill mid-fill would stop it. `json.dump` (the
in-place shape) has written half a document by then. `json.dumps` (the durable shape) has written
nothing. Run on a HEAD export of `adaptive_apex/` (1c5c10c1): the three tear plants are RED with
`JSONDecodeError` (torn board, torn joints), the stale plant is RED, the census plant is RED (25
findings), and the declaration plant is RED (the census and declaration plants were measured on the working tree before the edit, at 1c5c10c1). All 6 twins are GREEN. After the build: 11/11.
Scenario coverage: the tear covers every kill instant between truncate and the last byte, which is the case
the research names. It does not cover a kill after the rename and before the directory flush (a
power-loss case). `durable_replace` flushes the directory for that; it is outside this test.

## Break-test (drill step 14)

reused holdout: n/a (no fitted figure). Hindsight labels: n/a. Small N per cell: the census is
the whole population (25 of 25 sites), not a sample. Uncounted trials: one build. The first attempt
(`write_json` with `sort_keys`) failed its own twins and was replaced, as recorded above. Cost
differences: none. A settled ruling it re-opens: R-CL1104-1 (PROVISIONAL) chose the scheduled
population. That is untouched. The stale-rule change also leaves the population untouched: it changes
what "stale" means, to the docstring's own words. An existing module it duplicates: none. It uses
`durable_replace` and `DECLARED_SITES` as they are.

**Agreement:** the code (eight stores with readers, seventeen scratch or write-once sites with their callers traced),
the vault (CL-1418's backlog, after its two stale readings are explained) and the research (rename
where there is a reader, declare where there is none) agree on G1. The one disagreement is the vault's
description of the population (the watcher, and "84 inside gates"). It is explained above as two stale
readings that later commits cured, not as a contradiction between owners.
