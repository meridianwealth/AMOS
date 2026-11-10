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
