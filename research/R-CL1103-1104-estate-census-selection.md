# R-CL1103 / R-CL1104 — the estate's whole-tree censuses: which ones the builder's focused set selects, and which scheduled processes the in-place write census reads (F140, session A12, 2026-12-10)

Rows: CL-1103 and CL-1104 (vault `05-build/open-items.md`, logged by A12 on 2026-12-07 as the LIMIT leftovers of
CL-1091, research/R-CL1091-focused-store-census.md section 10). Base 200345c1 (wt-A12 synced 2026-12-10 ~20:25Z).

~~**Four-step: step 1 of 4**~~ *(struck 2026-12-10: step 2 landed, section 6)*

~~**Four-step: step 2 of 4**~~ *(struck 2026-12-10: step 3 landed, section 7)*

~~**Four-step: step 3 of 4**~~ *(struck 2026-12-10: step 4 results landed RED, section 9)*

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

## 6. Step 2: sources, fetched and quoted from full text

A research leg (research-leg agent, 2026-12-10) read each PRIMARY row below in full text. Some PDFs came through
a text extractor, and the fetch tool cuts a quote at about 125 characters, so each quote is an exact excerpt.
Figures marked "summarised" were not quoted and are second-hand. The CL-1091 note's three A rows (Gligoric et al.
2015, Celik et al. 2017, Elbaum et al. 2014) stand and are not repeated.

**Q1: selecting tests that read files, not code.**

| Grade | Source | Finding (verbatim excerpt) | Scope |
|---|---|---|---|
| A | Zhu, Legunsen, Shi, Gligoric, "A Framework for Checking Regression Test Selection Tools", ICSE 2019, doi 10.1109/ICSE.2019.00056. https://cs.cornell.edu/~legunsen/pubs/ZhuETAL19RTSCheck.pdf (PRIMARY, full text) | "Several tests were accessing .txt files on disk, which is not captured by any RTS tool used in our study." Bug Clover-1: "Moving a class does not update dependency cache." | Java tools only. No rule for directory listings or new files. No cost comparison. |
| A | Shi, Zhao, Marinov, "Understanding and Improving Regression Test Selection in Continuous Integration", ISSRE 2019, doi 10.1109/ISSRE.2019.00031. https://par.nsf.gov/servlets/purl/10175678 (PRIMARY, full text) | "Thus, Ekstazi has a relatively high risk to miss selecting a test affected by non-source-code changes." On stale state: "Timeouts can occur more often on CI machines in the cloud, out of the developers' control," | Java, Maven, Travis, 22 projects. Part of the non-code miss is configuration (a regex that ignored .txt). |
| A (argues the other way) | Legunsen, Hariri, Shi, Lu, Zhang, Marinov, "An Extensive Study of Static Regression Test Selection in Modern Software Evolution", FSE 2016, doi 10.1145/2950290.2950361. https://mir.cs.illinois.edu/~marinov/publications/LegunsenETAL16StaticRTS.pdf (PRIMARY, full text) | "Only 2 projects had safety violations, averaging 0.2% across all revisions of all projects evaluated." | On CODE, static selection is about as safe as dynamic. Silent on files read at run time, which is this gap. |
| A | Spall, Mitchell, Tobin-Hochstadt, "Build Scripts with Perfect Dependencies" (Rattle), OOPSLA 2020, doi 10.1145/3428237. https://arxiv.org/abs/2007.12737 (PRIMARY, full text) | "We model queries for information about a file (e.g. existence or modification time) as a read for tracing purposes," and "21% of the slowdown is from Fsatrace (due to hooking Windows kernel API)," | A build system, not test selection. It does NOT trace a directory listing; that code re-runs every time. So no source shows a NEW file caught through a recorded listing: O3/O4's listing leg is our own measurement (2 of 2 new-file culprits), not a cited result. |
| B | pytest-testmon documentation, https://testmon.org/local/ and its README (PRIMARY, the vendor's text; open-source plugin whose author sells a hosted service, testmon.net, $19 to $69 a month) | it does not track "static files (txt, xml, other project assets)" | Coverage-based; publishes no measurement. Shows the Python tool closest to O3 does not cover this gap. |

**Q2 (CL-1104): in-place rewrites under a kill.**

| Grade | Source | Finding (verbatim excerpt) | Scope |
|---|---|---|---|
| A | Pillai et al., "All File Systems Are Not Created Equal: On the Complexity of Crafting Crash-Consistent Applications", OSDI 2014. https://research.cs.wisc.edu/adsl/Publications/alice-osdi14.pdf (PRIMARY, full text) | "they are exposed independent of the file system (i.e, via process crashes), and are easier to reproduce." | Linux file systems; not NTFS. |
| B | Python documentation, `open()`, https://docs.python.org/3/library/functions.html (PRIMARY; the language's own specification, non-commercial) | mode 'w': "open for writing, truncating the file first"; "On most systems, the buffer will typically be 128 kilobytes long." | Says nothing of Windows rename atomicity. |
| B | Microsoft, TerminateProcess, https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess (PRIMARY; the vendor documenting its own OS) | "The TerminateProcess function is used to unconditionally cause a process to exit." | Does not say how Task Scheduler stops a task at its limit (unsourced). |
| B (argues the other way) | SQLite, "How To Corrupt An SQLite Database File", https://www.sqlite.org/howtocorrupt.html (PRIMARY; a project documenting its own tool) | "Setting PRAGMA synchronous=OFF can cause the database to go corrupt if there is an operating-system crash or power failure, though this setting is safe from damage due to application crashes." | Data already handed to the kernel survives a process kill. It does not cover data still in the process's own buffer, which is where an `open(p, "w")` writer holds it. |

**Decided on A:** a selector that follows code edges misses tests that read files (Zhu, Shi; Gligoric and
Celik before them), and the recording that a dynamic selector keeps goes stale (Shi, Zhu's Clover-1).
Legunsen's opposing result is about code, not files, so it does not reach this gap. For CL-1104, Pillai shows
process crashes alone expose in-place update bugs. The Python and Microsoft rows (B) together give the mechanism:
the truncate happens at open, and a kill ends the process unconditionally, so a kill between them leaves the file
empty or partial. SQLite's opposing row limits this to bytes the process has not yet handed to the kernel.

## 7. Step 3: options refined, and the recommendation

**O4 refined (CL-1103, CL-1390): a recorded read index, a per-test budget, and the rest named.**
1. **The recording.** `tools/suite_time.py reads --record` runs the suite under the audit hook of step 1 and
   writes `tools/test_reads_index.json`: per test file, the repo paths it opened and the directories it listed,
   recorded at a named commit. A directory all of whose tracked `.py` files a test read is stored as the
   directory (`dir/`), which also makes a NEW file there select the test, as the listing leg does. That keeps
   the file small enough to commit, so every worktree selects from the same recording.
2. **The selection.** `focused` adds every test whose recording reads a changed path, or lists or covers its
   directory, and whose recorded duration (the durations store) is at most **B** seconds. Every reader over B
   is PRINTED with its seconds ("reads your change, not run"), so the builder sees the risk and can run it.
3. **Staleness, stated where it is used.** The verb prints the recording's commit and how many commits it is
   behind. Changed tests are in the set anyway. A test written after the recording is unindexed until the next
   `--record`.
4. **`STORE_CENSUS` stays.** The append census's own walk is exact and current; the recording is a sample in time.
   The three walkers the row names come in through the recording (`test_git_env_census` at 19.0 s is over B=15 and
   would be NAMED, not run).

**What it does that the check does not require:** the row asks for three registrations. This selects every
file-reading test from what it was SEEN to read, so a census written next month is selected at the next recording
with no one registering it, and a new file in a directory a census lists selects that census.

**B is chosen by the gate, not here.** The step-1 curve was measured on all 66 events, so choosing B from it
reuses the holdout. The pre-registration fixes a rule for choosing B on the earlier part of the record and scores
it on the later part.

**Refinements considered and broken.**
- *Run every reader, no budget (O3).* Broken on cost in step 1: median 7,634 s serial.
- *Budget by the share of the estate a test reads.* Broken: `test_decline_staleness` reads 0 estate files and
  lists three directories, and it carries 5 of the 66 events.
- *Rank by past reds.* Broken: hindsight labels (break-test item 2), and it selects nothing new.

**RECOMMENDATION (CL-1103, CL-1390): O4 as refined, PROVISIONAL as R-CL1103-1**, with B as the gate chooses it.
If Hussain says no, the revert is to delete `tools/test_reads_index.json`: `focused` then adds nothing from it.

**Reconciliation.** The code (what runs) selects by import edge, loop reach and one registered census. The vault
(what was ruled) chose a census trigger over folder scanners (24e394f9) and kept scanners off. The research (what
is known) says code edges miss file-reading tests and that recordings go stale. The disagreement is an **unbuilt
intent**: CL-1091 built the safe rule for one census and named the rest as leftovers. The ruled scanners-off
stands; O4 selects by what a test READ, not by folder.

**Break-test before adopting (addendum 411's seven), on O4.**
1. *Reused holdout*: B is chosen on runs before 2026-11-25 and scored on runs from that date (the gate).
2. *Hindsight labels*: "red on a close" is read from the close record as written, not by reading the tests.
3. *Small N per cell*: 66 events over 23 tests; the held-out part is smaller still. No rate is claimed beyond
   the counts.
4. *Uncounted trials*: O0 to O5 and three refinements are counted here; B's candidates are fixed in the
   pre-registration.
5. *Cost differences*: the added cost is in serial seconds, an upper bound on the wall time.
6. *A settled ruling it re-opens*: scanners stay off (24e394f9). It widens the ruled set, hence PROVISIONAL.
7. *An existing module it duplicates*: `capability_inventory --check "test reads"` names append_census, pytest_launch, register_schema, suite_lanes and two gates, none of which records reads; `--check "audithook"` finds no module, and a grep for `addaudithook` finds `governance/path_inventory.py` (what one standing LOOP opens, in a child interpreter: a per-loop inventory, not a per-test one), the suite guards `suite_store_guard.py` and `suite_net_guard.py` (refuse writes and network; record nothing per test) and research fences. Also
   `governance/test_scanners.py` (by folder, the ruled-off route), `test_select.direct` (import edges),
   `STORE_CENSUS` (one walker). None records what a test reads.

**CL-1104, measured for step 3 (derived from data, 200345c1 synced to b923bd93; `store_write_census.census`
run with each scheduled script as its only "loop"):**

| Scheduled task | Script | Files reached | Launches | Undeclared IN_PLACE / MULTI_APPEND |
|---|---|---|---|---|
| AMOS Health Watcher (every 5 min) | `scripts/run_health_watcher.py` | 547 | 25 | 5 |
| AMOS Nightly Backup | `scripts/run_backup.py` | 172 | 0 | 3 |
| AMOS Health Checker Nightly | `scripts/run_health_checker.py` | 691 | 55 | 85 |

Among them are live-store writes on the commonest cadence: `adaptive_apex/health/watcher.py:112` `persist`
(`with open(self.path, "w", encoding="utf-8") as fh:`) and `scripts/run_health_watcher.py:44` `main` (the
heartbeat, `open(..., "w")`), every five minutes; and nightly `health/harmony_nightly.py:170` `save_joints`,
`health/crew_page.py:120`, `health/backfill.py:124/130`, `health/checkers/grounded.py:129/136`. Most of the
nightly's 85 are scratch worlds inside the `scripts/mc_*.py` gates its launch rule reaches (for example
`scripts/mc_f21_commit_route.py` `plants`), which are PRIVATE by the census's own classes, not stores. Not
measured: which of the 93 are torn-store exposures and which are private, one by one.

**CL-1104 options, broken.**
- *O0, keep the census on the loops.* Broken: the watcher rewrites its state in place every five minutes, and
  the nightly is killed at its task limit by record (`health/nightly_task.py`: "the scheduler recorded every
  night as terminated").
- *O1, the row's reading: add the nightly to `loop_scripts`.* Broken three ways: it misses the watcher and the
  backup; `loop_scripts` also feeds `cache_reader_census`, `store_read_census`, `suite_time.loop_reach_files` and
  `test_cl731_loop_reach`, so a "loop" that is not a daemon would change five consumers at once; and
  `test_f98_store_writes` would go red on 85 findings in the same act.
- *O2, declare all 93 in `DECLARED_SITES`.* Broken: a blanket declaration with no check of each site is the
  "blanket pass" the census docstring forbids.
- *O3, a SCHEDULED population beside the loops, read from the code, with a recorded backlog that may only
  shrink.* `scheduled_scripts(repo)` reads each tracked `scripts/*.cmd` for the one Python script it runs (the
  three task actions measured above name exactly these three files). A new test runs the census over that
  population: a finding NOT in the recorded backlog fails (a new torn-write route into a scheduled process cannot
  land), a backlog entry whose site is gone fails as stale (the record shrinks, never rots), and `loop_scripts`
  and its five consumers are untouched. The backlog is logged through the door as its own row, so fixing the
  watcher's and the nightly's store writes is a build of its own. This is `adaptive_apex/health/reach.py`'s
  record-and-raise-joiners pattern, applied to a census.

**What O3 does that the check does not require:** the row asks for the nightly. O3 reads every scheduled Python
process the code itself carries (three today), from its `.cmd` action, so a fourth scheduled task joins the census
by its `.cmd` file with no one listing it, and the watcher's five-minute writes, which the row did not know of,
are named.

**RECOMMENDATION (CL-1104): O3, PROVISIONAL as R-CL1104-1.** It widens a census, which is a change to a check,
and the backlog it records is a recorded act rather than a fix. If Hussain says no, the revert is to delete the
new test and `scheduled_scripts`.

**Leftovers named now.** (1) The backlog: the watcher's two five-minute writes and the nightly's store writes are
a door row to fix. (2) Whether a `.cmd` file a task runs is ACTUALLY scheduled is a live-state fact (the task
scheduler, not the code); a live-lane check against `Get-ScheduledTask` is a row of its own. (3) `health/reach.py`
counts the nightly as "what runs" and not the watcher or the backup: the same two-owner disagreement, logged, not
built here.

**Agreement so far (steps 1 to 3):** the stores, the sources and the options agree that the gap is wider than
both rows say and that a hand list repeats the defect. Where they disagree: no source shows a recorded LISTING
catching a new file (Rattle re-runs listings rather than trace them), so that leg rests on our own 2-of-2.

## 8. Step 4: pre-registration (committed alone, before the gate)

**Gate:** `scripts/mc_r_cl1103_1_read_index.py`, committed ALONE after this pre-registration and before any
scored run. Its inputs: a read recording made by `research/measure_r_cl1103.py run` (the step-1 recording, at
200345c1), the durations store (`governance/test_durations.py`), the close record
(`data/governance/close_runs/*-run*.txt`) and `git log` of this repository. It imports nothing from the build.

**The selector under test, written in the gate (the build ports it unchanged):** for changed paths P, add each
test T whose recording OPENED a path in P, or LISTED the directory of a path in P, or read every tracked `.py` of
that directory; run T if its recorded duration is at most B seconds, else NAME it.

**Arms on the same path (R-24).** RED is the same selector with an empty recording (the shipped verb adds
nothing from reads). GREEN is the recording. The TWIN is GREEN on paths no test reads (`research/*.md`).

**The split, fixed now (reused holdout, item 1).** DESIGN: close-run files whose mtime is before 2026-11-25
00:00Z, and code commits (a changed `.py` under adaptive_apex, scripts or tools) committed before that instant,
up to 200345c1. HOLDOUT: close-run files from that instant on, and code commits from it up to 200345c1. An event is
one "BAD T ... [red at HEAD" line naming a test file the recording shows reading a repo path.

**Criteria, fixed now:**
- **C1 (choice of B, design only).** B is the smallest of {10, 15, 30, 60} s whose DESIGN coverage (events of
  tests with duration <= B over all design events) is at least 0.70 AND whose median added serial seconds over
  design commits is at most 300. If none qualifies, that is the finding, and the build does not land.
- **C2 (holdout coverage).** At the chosen B, HOLDOUT coverage is at least 0.60.
- **C3 (holdout cost).** At the chosen B, the bootstrap 90% upper bound of the median added serial seconds over
  holdout commits is at most 400, on each seed.
- **C4 (plants: the four known culprits, through the selector).** For ecb017c3, 20bcb62f, 867cf91e and 245af6d6,
  GREEN selects or NAMES the red test on its real changed paths in 4 of 4; RED does so in 0 of 4 (materiality).
  How many are RUN at the chosen B, rather than named, is reported.
- **C5 (twin).** GREEN adds 0 tests for every `research/*.md` path.

**Seeds.** C3's bootstrap (1,000 resamples) runs on seeds 1103 and 20261210, and the fresh seed 20261211. Nothing
else is random.

A failed C1, C2, C4 or C5 is recorded as found and the CL-1103 build does not land on it. A failed C3 is recorded,
and B is then not adopted beyond the provisional build. **Agreement** is read across the stores (step 1), the
sources (step 2) and this gate.

**CL-1104 needs no simulation:** it moves no threshold. Its census population is read from the code, and its
proof is the plant-and-twin pair in the build (a planted `open(p, "w")` in a script a `.cmd` runs is a finding;
the same write through `durable_replace` is not).

## 9. Step 4: results (against the pre-registration 7824fd53)

**Simulation leg:** scripts/mc_r_cl1103_1_read_index.py (gate c385efad, committed alone after 7824fd53), run once,
2026-12-10, on the step-1 recording at 200345c1 and the close record as it stood. Exit 1. **Verdict: RED.**

| Criterion | Result |
|---|---|
| C1 choice of B (design: 53 events, 127 code commits) | **FAILED.** No candidate met both bars. B=10: cover 0.491, median 137.7 s. B=15: 0.623, 219.2 s. B=30: 0.698, 597.6 s. B=60: 0.792, 997.1 s. Coverage reaches 0.70 only where the cost is about twice the 300 s bar. |
| C2 holdout coverage (27 events) | not scored: C1 chose no B |
| C3 holdout cost (539 commits) | not scored: C1 chose no B |
| C4 the four culprits | held: GREEN reached 4 of 4 (all NAMED, because no B was chosen; the selector ran at B=0), RED 0 of 4 |
| C5 twin (794 `research/*.md`) | **FAILED.** GREEN added 4,734 test selections. The twin was mis-specified: tests read and list `research/` (the citation and verify-record checks), so a research note is not a path no test reads. |

**Disclosed.** The commit split is lopsided (127 design, 539 holdout) because `git log -n 2000` reached back only
to the design window's tail; the design events come from runs back to 2026-11-06. One run, no smoke run before it.

**What the RED says (R3: where a build does not move the verdict, that is the finding).** A recorded read index
FINDS the right tests (C4, and the 66 events of step 1), but at the pre-registered bar no per-test budget makes it
cheap enough: the reds that matter are spread across tests of every duration, and the tests that read the estate
are among the suite's slowest (`test_f98_store_writes` 708 s, `test_addendum_citations_are_quote_verified`
579 s). The gap is real and larger than CL-1103 says; this mechanism, at this bar, does not close it. **Nothing
is built for CL-1103 on this note.** Lowering C1's bar, or redefining the twin, would change the check in the act
of the build, which R3 forbids; each is a question for its own ruling, routed to amos-assistant.

**Options for the sitting, carried (not built):**
- R-CL1103-1a: adopt O4 at B=15 against a lower bar (0.62 design coverage for about 220 s per build). This is a
  change to the pre-registered bar, so it is Hussain's call, with its own pre-registration and a fresh holdout.
- R-CL1103-1b: make the expensive censuses cheaper instead (a census that checks only the changed files, against
  a recorded verdict for the rest), so the budget stops excluding them. That is a build per census.
- R-CL1103-1c: leave the focused set as ruled and move the catch to the close: a red file-reading test on a close
  is attributed by the recording to the commit whose paths it read (CL-1380 and CL-1381 were "cause UNKNOWN").

**Agreement:** the stores and the sources agree that file-reading tests are missed by code edges (66 events;
Zhu, Shi). The gate DISAGREES with the step-3 recommendation: the recording selects correctly but not cheaply
enough at the pre-registered bar. The recommendation is withdrawn for CL-1103, and the three options above go to
the sitting. CL-1104 (O3) needs no simulation and stands as recommended.

*Dated note under section 9, 2026-12-11 (session A12; carried at amos-assistant's relay of 2026-12-11, checked
here before writing):* **a second same-day miss of the CL-1390 kind.** A3's F314 / CL-1367 build `d69aa54f`
edited `adaptive_apex/prospecting/departures.py`; its focused set selected 17 files (72 with `--scanners`, as
relayed) and did not select the whole-tree cache census `tests/test_cl807_cache_pair_and_staleness.py`, which went
red on the live tip; the follow-up `c774030d` fixed it ("cache_reader_census flagged departures.py line 250 on the
live tip after d69aa54f, found by A4"). Its file's recorded duration is 185.6 s (`tools/suite_time.py slow
--by-file`, read 2026-12-11; 178.3 s as relayed), over every budget the gate tried (10 to 60 s), so a per-test
budget B would not have run it. It bears on the sitting's choice: it supports R-CL1103-1b (cheaper, incremental
censuses) over R-CL1103-1a (a lower bar on the same budgets). It is evidence for the sitting, not a re-score: the
pre-registration 7824fd53 and its RED result stand unchanged.

*Dated note, 2026-12-11 (session A12): CL-1104 BUILT on R-CL1104-1, PROVISIONAL.* `store_write_census.scheduled_scripts`
reads the three `scripts/*.cmd` (remark lines skipped) and returns `run_backup_nightly`, `run_health_checker_nightly`,
`run_health_watcher_cycle`; `tests/test_cl1104_scheduled_store_writes.py` runs the census over them. Re-measured on
1fbc6563 (derived from data, the same census): 89 undeclared sites under 87 distinct (file, function, line) keys,
recorded as the test's BACKLOG; the 2026-12-10 figures (5, 3, 85) were per process and overlapped. Leftover (1) above
is logged through the door as **CL-1418** in F98-IN-PLACE-STORE-WRITES (owned by A2), related to CL-1378 (the
nightly's unguarded read of the same heartbeat). Leftovers (2) and (3) stand unlogged as written in section 7.
