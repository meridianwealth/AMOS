# R-CL1103 / R-CL1104 — the estate's whole-tree censuses: which ones the builder's focused set selects, and which scheduled processes the in-place write census reads (F140, session A12, 2026-12-10)

Rows: CL-1103 and CL-1104 (vault `05-build/open-items.md`, logged by A12 on 2026-12-07 as the LIMIT leftovers of
CL-1091, research/R-CL1091-focused-store-census.md section 10). Base 200345c1 (wt-A12 synced 2026-12-10 ~20:25Z).

**Four-step: step 1 of 4**

**Why this note has four steps.** Both rows are engineering. CL-1103 adds tests to the builder's focused set,
whose shape Hussain RULED (FIX_DRILL.md dated addition 2026-11-16, ledger 24e394f9), and whose first widening,
R-CL1091-1 (addendum 1645), is still PROVISIONAL. So CL-1103's reading is self-resolved as **R-CL1103-1**, built
PROVISIONAL on this note (ledger 0766b79b's route). CL-1104 widens which processes a census treats as standing
writers. That is a change to a check, made here as the BUILD its own row asks for (R3), not in the act of another
build. Its reading is **R-CL1104-1**, also PROVISIONAL.

## 1. Route (R4)

**CL-1103, the claim with its file and quote.** `tools/suite_time.py` `focused` adds a census by its own walk only
for the censuses listed in `STORE_CENSUS`, and that constant reads
`{"tests/test_f200_append_census.py": "adaptive_apex.governance.append_census:files"}`: one census. The row names
three more (`tests/test_git_env_census.py`, the salted-hash scan in `tests/test_cl134_salted_hash_seeds.py`, the
structure survey in `tests/test_structure.py`).

**CL-1104, the claim with its file and quote.** `adaptive_apex/governance/store_write_census.py` `loop_scripts`
says "`LOOPS` read from `scripts/daemon_manager.py` by its syntax tree", and `census` defaults to it
(`loops = loops if loops is not None else loop_scripts(repo)`). `tests/test_f98_store_writes.py:37` and
`tests/test_cl731_loop_reach.py:52` read the same function.

1. *Our own cached data.* MEASURE-OWED: filled in section 2 from this tree.
2. *The failing thing's own docstring.* `focused` promises "each estate-wide store-write census (`STORE_CENSUS`,
   CL-1091) whose own file walk reads a changed path": store-write censuses only, so the other whole-tree tests
   are outside its promise, not a broken promise. `store_write_census` says "This module asks it of every member
   of `LOOPS`": its scope is the loops, by its own words.
3. *Provenance and its scope.* CL-1091's note scoped itself to the append census and named the rest as leftovers
   (its section 10). The F98 census was built for "a restart tree-kills a standing loop"; a scheduled task is
   not restarted by the daemon manager, but it can be killed by its own time limit
   (`adaptive_apex/health/nightly_task.py`, the nightly's task limit) or by a power loss, which the same
   docstring names ("a crash or power loss can stop it at any instruction").
4. *Who consumes the value.* CL-1103: the builder, before landing; a whole-tree test nobody selected goes red on a
   PEER's queued close. CL-1104: the nightly, the watcher and the backup write live stores every night.
5. *The store of what happened.* **Two owners contradict each other (clause (a)), and that is a finding:**
   `adaptive_apex/health/reach.py` `entries` reads "What runs: the daemon manager's standing loops, and the
   nightly" (`NIGHTLY = "scripts/run_health_checker.py"`), while `store_write_census.loop_scripts` reads the loops
   alone. The machine's task scheduler (read-only query, 2026-12-10) runs three more Python processes from the
   live tree: "AMOS Health Checker Nightly" (`scripts/run_health_checker_nightly.cmd` -> `scripts/run_health_checker.py`),
   "AMOS Health Watcher" (`scripts/run_health_watcher_cycle.cmd` -> `scripts/run_health_watcher.py`) and
   "AMOS Nightly Backup" (`scripts/run_backup_nightly.cmd` -> `scripts/run_backup.py`). No code names the two
   `.cmd` files of the watcher and the backup (`grep` over adaptive_apex, scripts, tools, tests: nothing).
   For CL-1103 the close record answers: on 2026-12-10 four closes (F197 -301, F195 -300, F09 -302, F200 -306)
   came back NOT_CLOSED on two whole-tree tests no focused set selected: `tests/test_single_history_channel.py`
   (CL-1381, red from `scripts/mc_cl1154_data_venue.py` at ecb017c3) and `tests/test_decline_staleness.py`
   (CL-1380, red from `adaptive_apex/runtime/cash_ledger.py` at 20bcb62f). Neither is one of the three the row
   names.
6. *The ledger.* No disposition of CL-1103 or CL-1104 (both rows OPEN, Status `—`).

Both claims survive the routing; step 5 answers them, and it widens both: CL-1103's population is larger than
three, and CL-1104's is three scheduled processes, not one.

**CL-1390 joins (amos-assistant, 2026-12-10, by mechanism; vault b084c3ae, door lines 8912de35).** Logged from
A6's draft: `focused` reaches `tests/test_decline_staleness.py` for a new module under `runtime/`, `execution/` or
`data_vendors/` only through `--scanners` ("line 215: `if scanners:`"), off by default as ruled (24e394f9). A6
measured `suite_time.py focused --paths adaptive_apex/runtime/cash_ledger.py` naming the test 0 times, and 1 time
with `--scanners`. It is the same gap as CL-1103 seen from one test: a test whose verdict a file it READS can flip,
selected by no default route. It is folded into this note and answered by the same build; scanners stay off.

## 2. Step 1: each option broken alone on our stores

**Measured on 200345c1, 2026-12-10, derived from data** (`research/measure_r_cl1103.py`; scratch output not
committed). Three stores were read: the FULL suite run once under an audit hook (`run`: 18,473 passed,
51 skipped, 4 failed, 1 error, all reds pre-existing at the base: `test_decline_staleness` (CL-1380),
`test_single_venue_discipline`, `test_cl853_tool_console_utf8`, `test_cl699_hermetic_aux`, and an error in
`test_promotion`); the durations store (`governance/test_durations.py`, by file); and the close record
(`data/governance/close_runs/`, 209 run files, every "BAD T ... [red at HEAD" line).

What the stores say:
- 695 test files read some repo path during their tests. 132 read at least a quarter of the 1,929 tracked
  estate `.py` files OR list an estate directory. Together they cost 7,747 s serial.
- In the close record, 31 test files were red at HEAD on a peer's close. **23 of them are file-reading tests in
  the index, with 66 of the record's red events**. The rest read the vault, the ledger or live stores (for example
  `test_health_benchmark`, 9 events; the register tests), which is outside this gap.
- The four recorded culprit commits whose changed path is known: ecb017c3 (`scripts/mc_cl1154_data_venue.py`,
  a NEW file, red `test_single_history_channel`), 20bcb62f (`adaptive_apex/runtime/cash_ledger.py`, a NEW
  file, red `test_decline_staleness`), 867cf91e and 245af6d6 (red `test_f200_append_census`).

The options:
- **O0, keep it as it is.** Broken on the record: 66 red events from file-reading tests landed on closes, and
  two of today's reds (CL-1380, CL-1381) failed four closes each.
- **O1, the row's reading: register the three named walkers in `STORE_CENSUS`.** Broken: the three
  (`test_git_env_census`, `test_cl134_salted_hash_seeds`, `test_structure`) carry 6 of the 66 events. It catches
  neither of today's reds. A hand list of three is the pre-mortem of CL-1091 ("a NEW estate-wide census was added
  and nobody registered it") already come true.
- **O2, a hand registry of every census found today (about 132 files).** Broken on cost and on drift. On cost: see
  O3's figures, which are the same population. On drift: the 211-file candidate list built from grep this morning
  missed `test_decline_staleness`, `test_cl853_tool_console_utf8` and `test_cl981_script_console_utf8`, all red on
  closes. A registry kept by hand drifts the way the grep did.
- **O3, a recorded read index (Ekstazi-style): add every test whose recorded reads include a changed path, or
  that LISTED the changed path's directory (a new file).** Catches 4 of the 4 known culprits, including both NEW
  files, through the listing leg. Broken on cost: over the last 192 code commits it adds a median of 107 test
  files, 7,634 s serial (p90 8,148 s), and the longest single file is 1,186 s. That is close to half the suite on
  every build. The pre-mortem of CL-1091 applies: a set that costly is run less, not more.
- **O4, O3 with a per-test cost budget B: run the indexed readers whose recorded duration is at most B
  seconds, and NAME the rest without running them.** Measured over the same 192 commits and 66 events:

  | B (s) | red events covered | tests added, median | serial s added, median / p90 |
  |---|---|---|---|
  | 10 | 42 / 66 | 42 | 152 / 162 |
  | 15 | 48 / 66 | 49 | 243 / 260 |
  | 30 | 53 / 66 | 69 | 645 / 674 |
  | 60 | 54 / 66 | 79 | 1,045 / 1,074 |
  | 200 | 61 / 66 | 99 | 3,739 / 3,780 |

  Attack on it: B is chosen on the same 66 events it is scored on (reused holdout). The step-4 gate must choose
  B on the earlier part of the record and score it on the later part. Attack on staleness: the index is a
  recording, and Shi et al. 2019 (step 2) found a stale recording was the way a dynamic selector missed. A test
  added after the recording is not indexed, though a CHANGED test is always in the focused set already. Attack on
  the cost figures: they are serial seconds; the focused run uses workers, and some of these tests already come in
  by import edge, so the added wall time is lower. That is not measured here.
- **O5, `--scanners` on by default (CL-1390's route).** Broken: it reverses the settled ruling 24e394f9
  ("Folder scanners (`--scanners`) stay OFF by default, as ruled"), and the folder scan selects by folder, not by
  what a test reads.

## 3. Gap (R3)

**CL-1103 / CL-1390. Missing:** a record of which tests READ which files, so the builder's set can select a test
whose verdict a changed file can flip without an import edge to it. **What the system does today in its
absence:** it selects by import edge, loop reach and one registered census. A file-reading test outside those
lands green on the focused set and red on the next peer's close: 66 events on the record.

## 4. Classification

Developer tooling. No money, venue order, universe, compliance, §51 or §46.3 amendment, append-only rewrite or
external send. B is a new number, but it is in the builder's selection, not in a trading decision path. It
widens the RULED focused set (24e394f9) a second time, on top of R-CL1091-1, which is still PROVISIONAL. Hence
R-CL1103-1 PROVISIONAL.

## 5. Pre-mortem: this fix failed in a month, why?

- The index went stale: a new census test was written after the last recording and was never selected.
- B was tuned to the events that chose it, and the next month's reds come from tests just over B.
- The focused set grew enough that builders stopped running it.
- The audit hook missed a read shape (a read in a child process, or an `os.walk` through a path the hook did not
  resolve), so a census was indexed as reading nothing.

