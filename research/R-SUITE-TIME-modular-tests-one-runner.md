# R-SUITE-TIME — how the estate spends its testing time, and the lean shape Hussain asked for

*Written 2026-11-04 by session amos-assistant on Hussain's word in the assistant
session: "what I need us now to look into is how can we make the tests run quicker?
we need to have tests modular and then one session doing full suite runs so that we
can spend more time building than testing", and his "yes" to writing it up, logging
one fault with the three builds and handing it. Research only: nothing here changes
code. Every figure below was READ from the estate's own records by a read-only pass
on 2026-11-04 (file and line given); none was produced by a run this note made.*

## §1 The question, and the one answer the records give

The ask has two halves: tests that run per module, and one runner for the whole
suite. The records say the second half already exists and the first half is three
small gaps, and that the time is not going where the question assumes.

**The full suite is not the cost.** Parallel on 16 workers it is 11 to 18 minutes on
a quiet machine (`research/R-F100-vault-readers.md:198`, 11 min 19 s at 9,988
collected; `MILESTONE_LEDGER.md:84881`, 13.6 min; `:86331`, 18.5 min) and 33 to 42
minutes under load (`:86900`, `:86912`). The nightly promotion already runs the whole
SEALED suite, both lanes, on the committed head every morning
(`adaptive_apex/health/release_promotion.py:270-295`, `tools/promote.py:77-127`);
on 2026-11-04 both lanes plus the export took at most 32 minutes
(`data/governance/promotion_runs/2026-11-04.log`, created 06:38:23, past step 1 by
07:10:31; hermetic 11,415 collected / 11,397 passed / 2 failed / 16 skipped; live
184 / 179 / 5 / 0).

**Where the time goes**, from the pytest rows every controller session writes to
`data/governance/repo_watch.jsonl` (`conftest.py:185-197`; 1,702 rows, 2026-10-23
to 2026-11-04) and the labelled close rows:

| what | measured |
|---|---|
| a hand-off close's gate run (`fold_close_gates`) | 41 runs, median 342 min, min 21, max 1,739 min, newest 2026-11-03 |
| a release gate run (`release_gates`) | 10 runs, median 294 min, 98 to 480 min |
| pytest wall time by hand across sessions, 2026-10-28 | 50.7 hours in one day; 11-03 32.5 h; 10-26 17.2 h |
| concurrent pytest sessions at the peak | 15 at once; 11 of them 8 minutes or longer |
| sessions of 8 minutes or more | 222, median 26.1 min; the longest 80 to 181 min |
| the whole nightly attempt, log created to last written | 5.2 to 8.4 hours a day, 10-29 to 11-03; the changed-module gates take most of it |

Nothing stores a per-test duration: `sealed_suite._pytest` measures `seconds`
(`adaptive_apex/governance/sealed_suite.py:261-268`) and `promotion.gate_record`
keeps status and counts only (`adaptive_apex/governance/promotion.py:275-277`); no
`--durations` output exists anywhere under `tools/`, `scripts/` or `adaptive_apex/`.
Every run passes `-p no:cacheprovider` (`sealed_suite.py:65`,
`adaptive_apex/governance/handoff_check.py:232`, `scripts/run_module_selftest.py:86`,
`tools/release.py:81`), so pytest's own last-failed selection cannot work either.

## §2 What already exists

| piece | where | what it does today |
|---|---|---|
| per-module self-test | `scripts/run_module_selftest.py:34-59, 86-90` | scans `tests/*.py` for an import line naming the module; runs those files SERIALLY, no `-n`; writes `data/runs/selftests/<slug>_<date>.json` with `dur_s` |
| the close's test selection | `adaptive_apex/governance/handoff_check.py` `select_tests` :599-631 | matches each cluster file by regex against the text of every test file, plus the addendum's FILES-line tests, declared tests and debt tests (:1388-1389) |
| the close's test run | `handoff_check.py` `run_pytest` :223-252 | ONE `pytest -v -rfE -p no:cacheprovider` process, serial, in the live tree; any red re-run in a HEAD worktree (:327-379, :404-423) |
| the close's gates | `handoff_check.py` `check_gates` :1273-1309, `run_fold_gates` :1255-1270 | head side THEN base side, one after the other, each in a hermetic export; within a side `release_gates.run_gates` uses 4 workers (:113, :456-526); per-gate timeout 900 s, 20 gates carry budgets of 2,601 to 13,122 s (:174-195); budgeted gates at most 2 at a time across all sessions (`BUDGETED_CONCURRENCY` :170) |
| the only import-closure selector | `adaptive_apex/governance/release_gates.py` `module_graph` :288, `closure` :300, `gate_index` :311, `select` :321 | an AST import closure that picks `scripts/mc_*.py` GATES for changed modules, never pytest tests |
| the lanes | `adaptive_apex/governance/suite_lanes.py:51-54, 99, 110`; `tests/live_state_tests.json` (135 entries over 66 files); `conftest.py:284-301` | hermetic deselects the live-state tests by name; a linked worktree defaults to hermetic (:261-262) |
| the one full-suite runner | `adaptive_apex/health/release_promotion.py` `start_daily_attempt` :270-295, `should_attempt` :245-259 | once per HEAD per day, detached, the full sealed suite in both lanes with 16 workers, then the changed-module gates, then the decision replay; one chain row a day in `data/governance/promotion_acts.jsonl` |
| the drill | `FIX_DRILL.md:38` (step 18 PROVE: "the FULL suite, collected and passed recorded before and after"), :132-133 (the report's SUITE section), :138 (DONE: the cluster's own tests pass at HEAD) | every build runs the full suite twice, by hand, in the shared tree, alongside every other session doing the same |

So the shape Hussain names, modular tests for the builder and one runner for the
whole suite, is built in pieces. The pieces are not joined into a policy, the
builder's selector is a regex over test text rather than the import closure the
gate selector already has, and the close repeats work whose answer is already on
record.

## §3 The three gaps, and what the system does in their absence (R3's form)

**Gap 1, selection.** There is no change-based TEST selection. A builder who wants
the tests a change reaches has the regex matcher and the module self-test; both are
text matches over import lines, both miss a test that reaches the module through a
second import, and both over-select on a common stem. The import-closure selector
exists for gates and is not applied to tests. In its absence the drill asks for the
full suite, twice, per build.

**Gap 2, the one runner.** The nightly promotion is the one runner in fact but not
in policy: the drill still owes a full suite per build, so the full suite runs
once a day by the nightly AND two to ten times a day by hand. The 50.7-hour day is
that overlap. Section 28.D already attributes a nightly failure to the module that
changed and to the cluster owning it; nothing is missing there but the drill's
words.

**Gap 3, the close.** The close's test step is serial (`run_pytest`, no `-n`), and
its gates run the head side and then the base side although the base side's verdict
is a function of a commit that cannot change: the same base commit's gate is re-run
by every close that shares it. There is no per-test timing recorded, so the next
round of cuts cannot be measured.

## §4 The proposal: three builds, no new runner, no new session

1. **Closure-based selection for builders.** Extend `release_gates.module_graph` /
   `closure` to select TEST files: a test is selected when its own import closure
   meets a changed module, plus every test the FILES line and the fault row name,
   plus the cluster's declared tests. `scripts/run_module_selftest.py` and the
   close's `select_tests` read the same selector, with `-n` on. The regex matcher
   stays as a second, additive source until the closure's recall is measured
   (below).
2. **The drill's PROVE step reads the closure set, and the nightly is the full-suite
   proof.** `FIX_DRILL.md` step 18 says: the closure set before and after, collected
   and passed, with the selector's version; the full suite is the nightly's, on the
   committed head, attributed by 28.D. A builder may still run the full suite; the
   drill no longer owes it. The hand-off report's SUITE section carries the closure
   counts and names the newest nightly row.
3. **The close stops repeating work.** `run_pytest` takes `-n` with worksteal; the
   base side of a gate is read from the gate record when one exists for (gate,
   base commit, gate file digest) and run only when none does; per-test durations
   are written from every controller session (`--durations=0` into a small store
   beside `repo_watch.jsonl`), so the second round is measured.

**Provenance of each figure in this note:** read from the files named, 2026-11-04,
by a read-only pass; the duration medians are over the rows that carry the label in
`data/governance/repo_watch.jsonl`; the "15–25 min parallel, ~1 h serial" figure in
`research/R-GIT-MULTI-AGENT-AND-LIVE-PROMOTION.md:172` is the only serial figure on
record and is not a measured run.

## §5 Break test of the proposal, before it is handed

**B1. A closure miss.** A test that breaks under a change outside its import closure
(a fixture file, a YAML the module reads, a string-built import, a monkeypatch by
name) is not selected and is caught by the nightly a day later. **Measured bound
owed by the build, pre-registered:** replay the last N landed commits; for each,
the tests that FAILED in the nightly against the tests the closure WOULD have
selected; the recall figure decides whether the regex source stays additive. The
build's gate is RED if recall on that replay is below the figure the drill accepts,
chosen before the replay.
**B2. Over-selection.** A hub module (the ledger reader, `durable_replace`,
`live_root`) sits in nearly every closure, so a change there selects most of the
suite. That is correct, not a defect: a change to a hub IS a change to everything.
**B3. The nightly fails for someone else's change.** It does today; 28.D names the
cluster. The drill's wording change moves no attribution.
**B4. Caching the base side.** Keyed on the gate FILE's digest as well as the base
commit, a gate edited since its last record re-runs; keyed on the base commit alone
it would read a stale verdict. The build keys on both or it is wrong.
**B5. `-n` in the close.** The live lane's tests that write under `data/health/`
(I02's) and the metamorphic test the release suite already deselects
(`tools/release.py:81-83`) are the known non-parallel cases; the close inherits the
same deselection or the same serial tail.
**B6. The 50-hour day was contention, not work.** Cutting the per-build full suites
removes the overlap that slowed every suite from 15 to 40 minutes, so the gain is
larger than the suites removed. This is an inference from the rows, not a measured
counterfactual; the build's durations store is what would measure it.

## §6 What this note cannot show

It read records; it ran nothing. No per-test timing exists, so which tests are slow
is unknown until build 3's store has a week. The close's own test step is inside an
unlabelled pytest row, so its share of a close is not separable from the gates. The
hermetic lane's count moved from 10,161 (2026-10-23) to 11,415 (2026-11-04); the
suite grows about a hundred tests a day, which is the reason the policy matters more
than any one-off cut.

## §7 Dated addition, 2026-11-04 (same day): the three legs this note was written without

*Added by amos-assistant after `tests/test_r24_proposal_legs.py` named this note among the
twelve without a graded source row, a simulation leg or an Agreement line (prod-18's
suite, relayed the same evening). §1 to §6 are unchanged. Nothing here changes the
proposal; it adds what the note owed under R-24 (c).*

### §7.1 Sources, graded

| Grade | Source | What it says | What it shapes here |
|---|---|---|---|
| A | Rothermel, G. and Harrold, M. J. (1996), "Analyzing Regression Test Selection Techniques", *IEEE Transactions on Software Engineering* 22(8), 529–551 | A selection technique is SAFE when it selects every test whose outcome the change can alter; safety is decided by which dependencies the technique can see, and a technique blind to a dependency class is unsafe on exactly that class | build (1) selects by import closure, which cannot see a test that reaches a module by a path string or a subprocess; §7.2 measures that class on our own tree, and it is why §4 pre-registers a recall replay before any selected run may stand in for the suite |
| B | pytest documentation, "How to use the cache" and the `--durations` option (pytest 8 docs, the tool's own pages) | `-p no:cacheprovider` disables the last-failed and duration cache; `--durations=N` prints the slowest N phases per run and `--durations-min` the floor | build (3)'s durations store is pytest's own `--durations` output written to a record, not a new timer; §2 found every runner passes `-p no:cacheprovider`, so no durations have ever been kept |
| B | pytest-xdist documentation, `--dist worksteal` (the plugin's own page) | work stealing rebalances tests across workers when per-test durations are unequal | §1's 11–18 min parallel figure already runs under it; the close's serial step is the one step that does not |

### §7.2 Simulation: closure-based selection over 60 commit worlds

`artifacts/suite_time/closure_selection_sim_2026-11-04.py`, output beside it. The
selector of build (1) — a test file is selected when it changed itself or its import
closure (`adaptive_apex/governance/release_gates.py` `module_graph`, `closure`,
`gate_modules` applied to the test's text) meets the commit's changed `.py` files — was
simulated over the last 60 commits touching code as worlds. 756 test files.

| Reading | Value |
|---|---|
| Share of test files selected, median over 60 worlds | 2.1% |
| p90 | 19.6% |
| Maximum (bd2cd248, a cost-registry change, 12 files) | 67.2% |
| Worlds selecting at most 10% of the suite | 52 of 60 |
| Worlds with a test file that NAMES a changed file as text and is not selected (the class Rothermel and Harrold call unsafe) | 47 of 60, 153 test files in all |
| Worlds containing a changed non-test file that no test file's closure reaches | 52 of 60 |

What this says: on the median change the selector runs a fiftieth of the suite, which
is the whole of the time saving; and on four worlds in five it leaves out at least one
test that names the changed file without importing it, so the selector is not safe on
this tree as it stands. That is the gap §4's recall replay is for: a selected run may
stand in for the suite only once the replay reads the string-named class into the
selection, or shows those tests do not fail on those changes. The 52 worlds whose
change no test reaches are not a selector defect: they are modules no test imports,
the census's own reading.

**Agreement:** the three legs agree. The literature says import-closure selection is
unsafe on dependencies it cannot see; the simulation finds that class in 47 of 60
recent commits on this tree; and §1's own-store measurement is what makes the saving
worth having (a fiftieth of 11–18 min on the median change). They disagree on nothing;
the simulation sharpens §5's B1 from a risk into a measured rate, and the build order in
§4 stands with the recall replay moved ahead of any selected run being trusted.

*Dated correction, 2026-11-04, same evening (prod-2f, the F139 builder, on reading §7.2):*
the 2.1% median in §7.2 is LOW, and for a reason that is itself a finding.
`release_gates.module_graph` does not read relative imports; prod-2f measured 132 of 723
modules using them, and 23 of a 60-test dynamic sample loading modules no closure held.
With relative imports read, the selector's median share is 19.3%, not 2.1%. The 47-of-60
string-named class stands as measured, and prod-2f's shipped arm already reads
`scripts/` and `tools/` strings a test names (the `adaptive_apex/` string form is being
added). Its 200-commit recall replay (295 co-change events, ae245438) reads 0.9525 on
imports plus test strings and 0.9661 with the name regex, against a proxy: the nightly's
own failures gave zero events, so the nightly remains the one proof. The same
relative-import gap is in the GATE selector (a change to `fee_ladder.py` selects 1 gate
where 298 reach it); prod-2f is logging that through the door with a ruling for Hussain,
because the fix grows the selected gate set about 2.5 times. §7.2's table is left as
run; its script reads the graph the estate ships, which is the point.
