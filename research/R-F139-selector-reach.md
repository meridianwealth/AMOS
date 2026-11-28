# R-F139 — what the suite and gate selectors can reach: CL-560's leftover, CL-574 and CL-623

Session adaptive-apex-oneclick-prod-0d, 2026-11-10. Cluster F139-SUITE-TIME-ONE-RUNNER, hand #2:
handed by Hussain in the assistant session, "release it from 2f and give it to the session ive
just launched", relayed by amos-assistant. Built in the worktree `wt-adaptive-apex-oneclick-prod-0d`
(ARCH-06 §28.F). **§6 was committed before any replay or dynamic run it governs.** The predecessor
note is `research/R-CL554-suite-time-build.md`, and its sources are not repeated here.

## 1. Route (R4), one claim per row

**CL-560: "the gate selector does not see a relative import."** The FILE and QUOTE are
`adaptive_apex/governance/import_graph.py`, docstring: *"It reads absolute imports only, which is
fault CL-560"*, and `gate_modules`, `node.level == 0`.
- Step 2 (the module's own docstring) states the gap, and step 6 (the ledger) answers half of it.
  Addendum 1103 built `adaptive_apex/governance/gate_closure.py` (`SELECTION = "imports"`, R-CL591-1,
  RATIFIED per the hand's own words), and `release_gates.gate_index` reads it. Addendum 1116 rules
  the thinning question: no thinning.
- Step 4 (who CONSUMES the value) found the remainder. `tools/promote.py` `_modules_of` still calls
  `RG.gate_modules` and `RG.module_graph`, the level-0 reader, to ATTRIBUTE every failing test and
  gate to the changed modules it reaches (ARCH-06 §28.D: *"the newest failed promotion is attributed
  by changed module first, and the cluster owning that module owns the failure"*). Clause (a): two
  owners disagree. The selector says 326 gates reach `adaptive_apex/execution/fee_ladder.py`. The
  attributor says 1 does.

**CL-574: "the harness set is conftest.py's static closure, which follows imports inside
functions."** The FILE is `adaptive_apex/governance/test_select.py` `Index.__init__`, and the QUOTE
is `self.harness = IG.closure(["conftest.py"], self.graph)`. The row's own measurement (2026-11-06)
answers it at step 5. Clause (c) applies: the row says *"Not replayed against the recall measure ...
so the narrowing is not proven safe"*, a declared ABSENCE of a measurement, not a bound. §6 owes it.

**CL-623: "a module two folders under tools/ selects no test."** The FILE is `test_select.py`, and
the QUOTE is `_names`: `{p.stem for p in d.glob("*.py")}`, with `direct_edges` `named("tools", ...)`
mapping only to `tools/{stem}.py`. Step 2: `scan` already globs `tools/hooks`, so the file is a node
with no in-edges. No owner explains it, so the defect claim SURVIVES.

## 2. Differential

**CL-560's leftover.**
- (G1) The attributor reads the old reader. This is supported: on this tree the attributor gives
  `fee_ladder.py` 1 of 326 reaching gates and `health/ledger.py` 29 of 326 (§5).
- (G2) Attribution is already correct because `promotion.attribute` is fed by another path. This is
  refuted: `tools/promote.py:144-145` is the one caller.
- (G3) Attribution is meant to be narrow, as a direct-import blame. This is refuted by its own
  docstring (*"the repo-relative module files the node's test file or gate reaches"*), and §28.D
  says "reaches", not "imports".

**CL-574.**
- (G1) The harness is too wide because function-level imports are followed. This is supported: the
  dynamic probe loads 12 harness modules and the static set holds 80 (§5).
- (G2) The 80 are right because some lane or hook loads them. This is open, and settled only by the
  probe in more lanes (§6, rule H1).
- (G3) The import-time closure alone is the harness. This is refuted on this tree: it gives 10 and
  misses `locked_append.py`, which `repo_watch.write`'s function-level import loads during
  `pytest_sessionstart`.

**CL-623.**
- (G1) Dotted and string references into a tools subpackage are unresolved. This is supported:
  `from tools.hooks import pre_tool_use` gives `parts == ["tools", "hooks"]`, and `hooks` is not a
  stem of `tools/*.py`.
- (G2) The hooks file is not scanned. This is refuted: `scan` globs `tools/hooks/*.py`, and the node
  is in the graph with no in-edges.

## 3. The gaps (R3)

- **CL-560 leftover.** The mechanism missing is attribution through the same closure that selects.
  Today a failing gate that reaches a changed module only through a package's relative import is
  attributed to nothing, or to a module it imports directly. The promotion row then names no owner,
  or the wrong one.
- **CL-574.** The mechanism missing is a harness set equal to what the harness LOADS. Today every
  change to one of about 66 modules that pytest's harness never loads selects the whole suite. That
  costs time, and it hides the real per-change set from the builder.
- **CL-623.** The mechanism missing is resolution of a module path below `tools/` (and below
  `scripts/` or `tests/`, the same code path). Today a change to a hook selects nothing, so a build
  that changes only a hook is proved by an empty closure set. What the mechanism does that the
  check does not require: it resolves ANY depth of package under the three roots, for dotted
  imports and for path strings alike, not only `tools.hooks`.

## 4. Classification and pre-mortem

**Classification.** None of the eight HALT classes applies. No money, venue order, universe,
compliance, §51 or §46.3 amendment, append-only rewrite or external send is involved. The one
candidate is "a NEW NUMBER in a decision path": CL-574 narrows what a close and a builder run. The
rule that decides it is fixed in §6 before measuring, and it adds no threshold the estate does not
already hold. Its acceptance figure is CL-554's ratified 0.95 recall, reused. CL-560's leftover
widens attribution (more owners named, never fewer). CL-623 only adds edges, so every selection
is a superset of today's.

**Pre-mortem: "a month from now this failed. Why?"**
- (a) A harness module loads another module lazily, two calls deep, and a change there broke every
  test while the narrowed harness selected a fraction. Guard: the probe in four lanes (rule H1), a
  pinned test that re-runs the probe in the hermetic lane and fails when the static harness stops
  covering it, and the nightly as the backstop.
- (b) Wider attribution names a second owner for every failure through a hub module, and the §28.D
  reading turns to noise. This is a measured price, read in §7. Attribution names the CHANGED
  modules reached, so a hub that did not change cannot appear.
- (c) Resolving subpackages adds a false edge, for example a string `tools/x/y.py` in a docstring.
  This over-selects and is safe. String edges stay limited to the shipped arm ("tests").

## 4a. Sources, graded (beyond R-CL554 §1)

| Grade | Source | Says | Use here |
|---|---|---|---|
| A | Python Language Reference, §7.11 *The import statement*, and the `importlib` docs (primary) | an `import` executes when control reaches it; one inside a function runs only when the function is called | why an import-time closure is the right default edge set, and why one hop into CALLED modules is still owed |
| A | pytest docs, *Writing plugins: conftest.py local per-directory plugins* (primary) | a root conftest is imported at startup and its hooks run for every session | conftest's own imports, function bodies included, are harness |
| A | Legunsen, Hariri, Shi, Lu, Zhang & Marinov 2016, *An extensive study of static regression test selection in modern software evolution*, FSE | **argues the other way**: class-level static RTS was mostly safe but missed tests where dependencies were dynamic | narrowing a static set needs a dynamic check, which H1 is |
| A | Zhu, Legunsen, Shi & Gligoric 2019, *A framework for checking regression test selection tools*, ICSE | RTS tools ship safety bugs that only a differential check finds | the probe compares static against dynamic each run, not once |

The Python and pytest documentation readings are from the documents as known to the author. They were
not re-fetched this session, which is noted as a limit.

## 5. Measured on this tree (05e51ea8, the worktree)

| Reading | Value | How |
|---|---|---|
| gates reaching `adaptive_apex/execution/fee_ladder.py` | 326 of 374 | `RG.gate_index` (gate_closure imports) |
| ... attributed by `promote._modules_of` | 1 | the same gates through `_modules_of(root, RG.module_graph(root))` |
| gates reaching `adaptive_apex/health/ledger.py` / attributed | 326 / 29 | as above |
| `select(["tools/hooks/pre_tool_use.py"])` | 0 tests, `unreached` | `test_select.Index` on 792 test files; `tests/test_shell_law.py` and `tests/test_cl620_write_trap.py` import it |
| static harness `Index.harness` | 80 modules | today's selector |
| import-time harness (function bodies stripped everywhere) | 10 | AST transform, prototype |
| one-hop harness (conftest's own imports, the full imports of those, then import-time edges) | 14 | prototype |
| repo modules loaded by a one-test pytest session, hermetic lane | 12 under the harness (11 under `adaptive_apex/governance`, and `adaptive_apex/__init__.py`), plus `conftest.py` and `tests/__init__.py` | `mc_cl554_suite_time._CHILD` on a planted trivial test, removed after |

The one-hop arm holds every module the probe loaded. The import-time arm misses `locked_append.py`.

## 6. Pre-registration (committed before the runs it governs)

**Arms for the harness.**
- **H-A0:** today's static closure over every import, function bodies included.
- **H-A1:** the import-time closure. Edges are imports outside any function body, from conftest
  itself onward.
- **H-A2:** conftest's every import, then every import (function bodies included) of the modules
  conftest imports directly, then import-time edges onward. The basis is chosen a priori: conftest
  calls functions of the modules it imports, so their function-level imports run during a session,
  while modules further out are reached through import-time code only unless a called function
  calls further. That last case is what H1 tests.

**Rules, fixed now.**
- **H1, coverage.** The probe is a one-test pytest session over a planted passing test, plus a
  second planted test that FAILS. It runs in four configurations: hermetic lane, live lane, unset
  lane, and `-n 2` under xdist. It records every repo `.py` loaded, minus the planted tests and the
  `WHOLE_SUITE_FILES`. An arm is ADMISSIBLE only if its harness holds every such module in all four.
- **H2, replay.** CL-554's co-change replay (`scripts/mc_cl554_suite_time.py --replay`, its own 200
  events from e9d17888) runs at the new selector version. An admissible arm may ship only if it
  loses ZERO events that H-A0 hits, pooled, AND the shipped recall stays at least 0.95 (CL-554's
  ratified figure). Zero is chosen because one lost event is a test a change reached that the
  narrowed set no longer runs, and no noise model excuses a structural loss.
- **H3, choice.** Among arms passing H1 and H2, ship the one with the smallest harness. If none
  passes, ship H-A0 and record that the narrowing failed.
- **H4, the dynamic sample.** CL-554's 60-test sample re-runs at the new version. A test with a
  Python miss that was NOT a miss at test-select-3 is a regression, and it blocks the ship whatever
  H2 says.

**CL-623 and CL-560's leftover carry no threshold.** Both are monotone (a superset of edges, a
superset of attributed owners). Each has a RED plant on HEAD and a GREEN twin. The replay at the
new version (H2) also reads CL-623's added edges, because they change the version.

## 7. Results

*(Appended after the runs. Nothing above this line changes after commit.)*

### 7.1 H1, the probe

Records are under the F139 selector-reach folder in `artifacts/`, at test-select-4. The gate reads
the newest numbered run (`_r3`), and the unnumbered file is kept. `_r1`, `_r2` and `_r3` read
identically, as in the table below. `_r2` and `_r3` re-ran the probe after its own writes were moved
to exclusive creates, which the commit route's record-writer census required.
- **The first run** (the unnumbered file) was a defect of the gate, not of the selector. The live
  lane keeps only DECLARED tests, so it deselected both probe tests (rc 5) and loaded less.
- **The second run** declared them for every lane, and the hermetic and xdist runs deselected them
  instead. `gate_report` kept the first record (CL-205), so this run exists only in its scratch
  output. It is stated here so the count of trials is whole.
- **`_r1`** declares them for the live lane alone. Every configuration ran both tests (rc 1, one
  planted failure). The xdist run wrote 3 process records (controller and two workers).

| Configuration | Harness modules loaded | Missed by one-hop | static | import-time |
|---|---|---|---|---|
| hermetic | 10 | 0 | 0 | 3 |
| live | 10 | 0 | 0 | 3 |
| unset | 10 | 0 | 0 | 3 |
| xdist2 | 10 | 0 | 0 | 3 |

In the probe's copy, the arm sizes are one-hop 14, static 37 (no `scripts/` or `tools/` in the
copy) and import-time 8. **Admissible: one-hop and static. Import-time is refused**, because it
misses `locked_append.py` and two others that functions conftest calls import. The copy loads the
same 10 modules the in-place run of §5 loaded (11 there, counting `adaptive_apex/__init__.py`,
which is a whole-suite file), so the copy is faithful on this measure.

### 7.2 H2, the replay

`replay_test-select-4.json` uses CL-554's own events. There are 200 co-change commits and, new
since test-select-3, 9 nightly events from the promotion chain, for N = 304.
- **Harness lost events, one-hop against static: 0.**
- Shipped recall is 0.9671, against 0.9661 at test-select-3. The arm alone reads 0.9572.
- Commits whose change selected the whole suite fell from 17 under the static harness to 9 under
  one-hop.
- H2 PASSES, and by H3 one-hop ships.

### 7.3 H4, the dynamic sample

At test-select-4 the sample's Python misses are 1 test (`test_health_benchmark.py`), against 2 at
test-select-3. It has no new miss. Data misses are 1, against 3.

### 7.4 The fixes, on this tree

| Reading | Before | After |
|---|---|---|
| gates attributed to `fee_ladder.py` / reaching it | 1 / 326 | 327 / 327 |
| gates attributed to `health/ledger.py` / reaching it | 29 / 326 | 327 / 327 |
| tests a change to `tools/hooks/pre_tool_use.py` selects | 0 | 7 (the two importers, and five that name the file in a string) |
| harness modules | 80 | 14 |
| tests `data_vendors/market_data.py` selects | all 793 (harness) | 636 |

Gates: `scripts/mc_f139_selector_reach.py` GREEN, 4 of 4 plants RED. `scripts/mc_cl554_suite_time.py`
GREEN at test-select-4, 7 of 7 plants RED.

## 8. Break test (drill step 14)

- **Reused holdout.** H2 reads CL-554's pre-registered events unchanged, and H-A2 was chosen in §6
  before the replay ran. The only figure carried over is the ratified 0.95.
- **Hindsight labels.** None. The probe and the replay read code and history, not outcomes chosen
  after the fact.
- **Small N.** N is 304 events. "Zero lost" is structural: an event lost by narrowing is one the
  static harness selected only through the whole suite. The 9 nightly events are the first real
  failures this selector has met.
- **Uncounted trials.** H-A1 and H-A2 were each measured once. The two broken probe runs are
  recorded and changed no rule.
- **A settled ruling re-opened.** None. Addendum 1116's "no thinning" governs GATES at a close.
  CL-574 narrows the harness of the TEST selector, which the drill's step 18 reads, and it selects a
  superset wherever H1 sees a load.
- **A module duplicated.** None. Attribution reuses `test_select.Index`, which `gate_closure`
  already builds on, and the harness reuses `direct_edges`.
- **Found by the break test.** A gate's reuse key (`gate_closure.closure_digest`) reads `TS.scan`,
  which now resolves `tools/**`. Keys of gates that reach a tools subpackage change once, so a
  stored GREEN reads as unreusable once. That is the safe direction, and it is recorded, not fixed.

**Agreement:** code (what runs), vault (CL-560's ruling, and CL-574's "waits on the replay F139
owns") and research (static RTS needs a dynamic check) agree on the shape. The legs DISAGREE in one
place: CL-554's rule 3 now reads "retire the regex" (9 nightly events, none missed, lower bound
above 0.90), while the close still runs the regex additively. That is a separate act on
`handoff_check`, logged as a fault rather than taken here.

## 9. CL-625: following CL-554's rule 3 (Hussain at this terminal, 2026-11-10, "yes build cl625 here")

### 9.1 Route and gap

**The claim.** The FILE is `adaptive_apex/governance/handoff_check.py` `select_tests`, and the QUOTE
is *"The regex stays ADDITIVE: the pre-registered replay in `scripts/mc_cl554_suite_time.py` decides
whether it may ever go."* That replay now decides it: `regex_retired_by_rule` reads true at
test-select-4 (§7.2).

**The gap.** Nothing acts on the rule. The close still unions the regex's picks with the closure's.
The nightly's per-cluster look (`adaptive_apex/health/assignment_health.py`, `closure=False`) reads the
regex ALONE and RUNS what it selects (`run_tests` defaults to True), so the nightly's test set is chosen
by a matcher the rule has retired.

### 9.2 Measured before the rule below (read-only, on this tree at 8a6c5729, 146 clusters with files)

- **Cost.** The regex picker took 37.0 s over all clusters. The closure took 15.2 s to build its index
  once, plus 1.0 s to select for all clusters. Selection SIZE is the nightly's real cost: median 10 test
  files per cluster for the regex, against 201 for the closure.
- **What the close would lose.** Dropping the regex from the close loses 30 test-cluster pairs in 22
  clusters, which are 12 distinct (test, file) matches. Every one, read by hand, is the file named in a
  comment, a docstring or a label string: a struck list in `test_f47_held_book_series.py`, a node id
  passed as data in `test_cl599_close_results.py`, and the rest prose. None is a dependency the test
  executes.

### 9.3 Pre-registration for the nightly's look (committed before it is measured)

**Arms.**
- **N0:** the regex alone, as today.
- **N1:** the DIRECT arm. A test is selected when its own import or string edges (one step of the
  shipped arm's graph, before closure) name a cluster file, plus the `extra` tests.

**Rule, fixed now.** N1 replaces N0 only if BOTH hold, over every cluster with files in
`tools/fold_clusters.py` at the measuring commit:
- **(i) Budget.** N1's total selected test files is at most N0's total. Its cost is the run it causes,
  and a total no larger cannot move the nightly past the budget N0 runs inside today.
- **(ii) Reach.** Every (cluster, test) pair N0 picks AND the closure confirms reaches a cluster file
  either is in N1, or the test reaches the file only transitively. That is, N1 loses no test that
  imports or names a cluster file directly.

Otherwise N0 stays for the nightly and is renamed, in code and docstring, a budget SAMPLER rather than
the selector of record. The close's change, closure only with the regex retired, follows rule 3
whichever way this goes.

### 9.4 Results

*(Appended after the measurement; §9.1 to §9.3 are unchanged since 01744ddb.)*

**The rule's measurement.** `scripts/mc_f139_selector_reach.py --nightly`, record `nightly_test-select-4_r1`
under the F139 selector-reach folder in `artifacts/`, over 146 clusters:
- (i) Budget: N1 selects 2,767 test files against N0's 2,785, so it holds.
- (ii) Reach: no test that imports or names a cluster file directly is lost, so it holds.
- **N1 ships**, as `handoff_check.NIGHTLY_ARM = "direct"`, and `"regex"` reverts it. A read-only
  run at 01744ddb, before the new tests existed, gave 2,759 against 2,777, the same verdict.

**The close.** `handoff_check.REGEX_RETIRED = True` makes the close and the builder select by the closure
alone, and `False` puts the regex back beside it. The regex survives as `_regex_tests`, in two places: the
fallback when the index cannot be read, and the arm a mini `tests_dir` is measured with (CL-554's gate
and the F91 plants).

**Gate.** `scripts/mc_f139_selector_reach.py` is GREEN with 6 invariants and 6 of 6 plants RED. The new
plants are P5 (the regex beside the closure) and P6 (the nightly by regex), against invariants I5 and I6
on the live tree's index: `scripts/loop_background.py`, whose test `test_cost_block_publication.py`
names it only in a docstring, against `test_cell_cost.py`, which imports it.

**Plants on HEAD.** `tests/test_f139_selector_reach.py`'s CL-625 plants were run in an export of HEAD
01744ddb, with only the new test file added. Both read RED, on the prose-only assertion. The twin and
the earlier seven read GREEN.

**Break test.**
- **A settled ruling re-opened:** none. Addendum 1116 governs GATES, and rule 3 is CL-554's own
  pre-registration.
- **Small N:** 146 clusters is the whole population, not a sample. The 12 regex-only matches were
  each read by hand.
- **Duplication:** `direct` reads the one `Index`, and no second reader is added.
- **The price:** a test that names a file only in prose, and is broken by a change to that file's
  CONTENT, is no longer run by the close. Such a test reads the file as text, which is the case
  `test_select`'s string edges already carry when the name is a string constant. A comment or a
  docstring is not one.

**Agreement:** the code (the regex adds only prose matches), the rule (CL-554 §2 rule 3, on 9 nightly
events) and the hand reading agree. They disagree nowhere found.
