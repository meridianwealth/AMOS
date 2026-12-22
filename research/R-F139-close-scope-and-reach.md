# R-F139-close-scope-and-reach: what the selector reaches, and what check T selects from (F139 / CL-1251, CL-1252, CL-1329)

Session A8, worktree wt-A8, 2026-12-22. Hand: F139-SUITE-TIME-ONE-RUNNER, batch B-2026-12-21 (Hussain, "okay
approved"). All three rows are owner eng, needs-ruling no. Built on 62616e1b. Data and scripts:
`research/data/R-F139-close-scope/`.

## 1. Route (R4, in order)

**CL-1251.** Claim: `adaptive_apex/governance/import_graph.py` `_parents` says *"never the root
`adaptive_apex/__init__.py`, as before"*, and `adaptive_apex/__init__.py` line 4 runs
`from adaptive_apex import token_owner as _token_owner` in every process, so a change to `token_owner.py`
selects only the tests that name it.
- Step 1 (our own data): the row's 40-file runtime trace (A11, 2026-12-09) loaded token_owner in 40 of 40.
- Step 2 (the failing thing's own docstring): `test_select.py` LIMITS says *"A dependency neither imported nor
  named in a string (a name built at run time) is not seen"*. token_owner IS imported, by the one file every
  process runs. The limit does not cover it: the docstring and the code disagree, which is the finding (clause a).
- Step 5 (the store): measured on this tree, §8: 14 of 1,430 test files at 62616e1b. **Answered at step 5.**

**CL-1252.** Claim: `test_select.py` `direct_edges.bare()` reads *"`import x` after a sys.path insert ... every
folder that holds the name"* but looks only in `_names(root, "tools")`, `_names(root, "scripts")` and the test
helpers, each `glob("*.py")` one level deep; `tests/test_cl691_session_routing.py` line 25 inserts
`ROOT / "tools" / "hooks"` and imports `prompt_pointers` bare.
- Step 2: the module docstring's BELOW THE ROOTS paragraph (CL-623) promises a module below a root folder is
  *"resolved from a dotted import or a path string at any depth"*: a bare name is neither, so the docstring is
  silent and the code is consistent with it. Silence is not an explanation (clause b).
- Step 5: §8, `select(['tools/hooks/prompt_pointers.py'])` -> 0 tests, unreached. **Answered at step 5.**

**CL-1329.** Claim: `adaptive_apex/governance/handoff_check.py` `verify` selects T by
`files = list(getattr(c, "files", ()) or ())` then `(select_f or select_tests)(files, ...)`, while `check_gates`
selects by `RG.select(rng["changed"], index)` from `close_range`.
- Step 2: `verify`'s docstring says nothing of T's scope; `check_gates` names the fold's range. Two owners of
  "what the close re-proves" read two different scopes: a contradiction between owners is the finding (clause a).
- Step 4 (who consumes): the close queue and the nightly re-verify, both through `verify`.
- Step 5: the row's 51-close census (A13, `data/governance/close_queue.jsonl`), and §8's live-hand measure.
  **Answered at step 5.**

## 2. Differential

| Row | Candidate gap A | Candidate gap B | What separates them | Read |
|---|---|---|---|---|
| 1251 | the root `__init__`'s import-time closure is not whole-suite (missing *reach*) | `_parents` should add the root `__init__` to every module's parents (missing *edge*) | conftest imports `adaptive_apex` at top level (conftest.py lines 181, 204, 250), so EVERY test session runs the root package: the edge reading would select every test that imports any module, which under conftest is every test. Both give the whole suite; A also covers a test that imports nothing, which conftest makes true of every test, and leaves the gate selector (`release_gates`) untouched | **A** |
| 1252 | `bare()` does not resolve below the roots | the test should import by dotted name (test-side fault) | the import IS legal Python and the selector's docstring already resolves bare names "every folder that holds the name"; a selector that depends on how tests are spelled is the gap | **A** |
| 1329 | T reads the declared claim, not the fold (scope) | the claim is wrong: clusters should declare everything they touch (record) | a claim is EXCLUSIVE by construction (`fold_clusters.Cluster.files` excludes `SHARED_WRITES`), so shared modules can never be declared; and a close-only or long-range fold carries other clusters' commits that no claim names | **A** |

## 3. Gap (R3)

- **CL-1251.** Missing: the selector has no notion of what the package runs at import. Today a change to
  `token_owner.py` (or anything a future root `__init__` imports) is proven on the 14 tests that name it; the rest
  wait for the nightly. **What the mechanism does that the check does not require:** it follows the root markers'
  import-time closure ONWARD (a module token_owner imports at import is boot too, and so is anything
  `scripts/__init__.py` or `tests/__init__.py` ever imports), and it adds the boot set to `Index.reach`, which
  `tools/promote.py`'s §28.D attribution reads, so a nightly red is attributable to boot code.
- **CL-1252.** Missing: a bare name below a root folder is not a name. Today a hook change selects no test and
  is listed unreached. **Beyond the check:** the edge is read in EVERY file, not only tests, so a hook importing
  a sibling hook bare (`session_start.py` and its neighbours) is a closure edge too; and the import-time reader
  (harness, boot) resolves the same names.
- **CL-1329.** Missing: T has no reader of the fold. Today T certifies the claim and the close is read as
  certifying the fold. **Beyond the check:** T records its scope (`out["t_scope"]`: declared, fold_only,
  bookkeeping), names the outside-the-claim paths in its detail, and FAILS when the fold cannot be read, so a
  narrowing is never silent; the nightly re-verify, which calls the same `verify`, inherits all of it.

## 4. Classification

None of: money, a venue order, the universe or compliance, a §51/§46.3 amendment, an append-only rewrite, an
external send. **A new number in a decision path?** No threshold or figure: the change is which paths a selection
reads. `role_cases.BOOKKEEPING` is an existing constant (three files) reused, not a new number. Eng, no ruling, as
the rows record.

## 5. Pre-mortem — "assume this failed in a month: why?"

1. **T got slower and the close route got worse.** The close route already delivers few verdicts
   (`research/R-VERIFY-DESIGN-2026-12-10.md`: 2 CLOSED in 52). §8 measures it: of 8 live hands, 3 (F48, F170,
   F255) carry 131-195 commits in range, and T's selection rises from 44-556 to ~1,320 of 1,430 test files.
   The full suite on 16 workers is 11-18 minutes (`R-SUITE-TIME` §1), so the cost is bounded by one suite;
   G already reads the same range. Accepted and NAMED: the wide ranges are `own_commits`' "keep unless another
   close answers for it" rule, which is CL-573's, not this build's.
2. **More reds at T.** A wider set meets more pre-existing reds; `_judge_reds` excuses only reds another OPEN
   fault owns. That is the close's existing rule (CL-855 territory), and a red on a changed path is exactly what T
   should see. Not mitigated by narrowing.
3. **The bookkeeping exemption hides a code edit.** A fold that edits a FUNCTION in `fold_clusters.py` is read one
   step out, not by closure. Mitigation: a declared bookkeeping file stays in the closure; the one-step set holds
   every direct importer, so an import-breaking edit is caught; the residue is named in §10.
4. **Bare-name over-selection.** A future `tools/x/json.py` would become an edge from every `import json`.
   Measured 0 duplicate stems, 0 clashes with top-level names, 0 with stdlib or installed packages at 62616e1b;
   `test_twin_below_root_stems_are_unambiguous_on_this_tree` turns red when that changes, so the cost is seen.
5. **The default fold reader fires in planted test worlds.** It fires only when T runs or reads its static half
   AND no `select_f` is planted, the same "planted world" convention `known_cl` and `is_commit_f` use.

## 6. Sources, graded

*Dated note, 2026-12-22 (Hussain's standing rule, ledger addendum 1833, relayed by amos-assistant: a source counts
only on its FULL text).* Only the Python Language Reference row was read in full (below). None of the others was: the papers are not in the reading
list (`C:/Users/info/OneDrive/READING LIST FOR EDGE/`, searched by name), and the documentation readings were carried
from `research/R-F139-selector-reach.md` §4a and the module docstring, not re-read. **Every row is NOT USED**, its
citation sent to amos-assistant to request; no claim, option or recommendation here rests on any of them. The build
rests on our own measurements (grade D: §8, §9, and the rows' runtime traces, token_owner loaded in 40 of 40 sampled
test files, `tests/test_cl691_session_routing.py` loading `tools/hooks/prompt_pointers.py`).

| Grade | Source | Status | What it would bear on |
|---|---|---|---|
| A | Python Language Reference ch. 5 *The import system*, https://docs.python.org/3/reference/import.html (primary; 3.15.3 docs, "Last updated on Dec 21, 2026"), **read in FULL on 2026-12-22**, in two fetches covering the whole page through §5.9 *References* | USED. §5.2.1: *"When a regular package is imported, this `__init__.py` file is implicitly executed"* and *"Importing `parent.one` will implicitly execute `parent/__init__.py` and `parent/one/__init__.py`"*; §5.5: *"If the `path` argument is `None`, this indicates a top level import and `sys.path` is used"* | CL-1251: every import of any `adaptive_apex.*` module runs the root `__init__`, and so what it imports at import (the boot set); CL-1252: a one-part name is looked up along `sys.path`, so a directory inserted there makes its files importable by bare name |
| (A) | pytest docs, *conftest.py: local per-directory plugins* | NOT USED | the root conftest imported at session start (shown here instead by conftest.py's own top-level imports, lines 181, 204, 250) |
| (A) | Gligoric, Eloussi & Marinov 2015, *Practical regression test selection with dynamic file dependencies*, ISSTA | NOT USED | file-level selection's safety condition |
| (A) | Shi et al. 2019, OOPSLA (static RTS unsafe where a dependency is hidden) | NOT USED | hidden dependencies |
| (A) | Legunsen et al. 2016, *An extensive study of static regression test selection in modern software evolution*, FSE | NOT USED; would argue the other way | static RTS mostly safe in practice |
| (A) | Zhu, Legunsen, Shi & Gligoric 2019, *A framework for checking regression test selection tools*, ICSE | NOT USED | differential checking of selectors |
| (A) | Machalica, Samylkin, Porth & Chandra 2019, *Predictive test selection*, ICSE-SEIP | NOT USED; would argue the other way for CL-1329 | a measured subset instead of the full closure |

**The argument the other way, stated without leaning on a source:** a close could run a measured SUBSET of the
fold's closure rather than all of it, accepting a known miss rate, to keep the close route fast. Weighed on our own
figures: one full suite is 11-18 minutes on 16 workers (`R-SUITE-TIME` §1, our measurement), the widest live fold
selects ~1,320 of 1,433 files (§8), and no miss rate for any subset rule has been measured here. The build takes the
full closure and records the scope it read, which is what a later measured subset rule would need.

## 7. Reconciliation

- **Code vs vault.** The vault rows describe the code exactly (both re-measured, §8). No stale document.
- **Code vs research.** The one source used (§6, the Python reference, read in full) says the root `__init__` runs
  on every import of a submodule and bare names resolve along `sys.path`. Against that and our own runtime traces, the code's own LIMITS
  paragraph names only run-time names as unseen. The boot and below-root misses are UNBUILT INTENT: the docstring
  already says the root markers are whole-suite and that a bare name resolves to every folder holding it; the code
  stopped one step short of each.
- **CL-1329 vs CL-554's ruling.** CL-554 (addendum 1079) made the closure set what a build owes and the nightly the
  full-suite proof; it did not rule T's scope. Selecting from the fold re-opens no ruling: G has read the fold since
  CL-573, and T now reads the same range. The subset argument (§6) is a cost argument; at our scale the honest
  answer is the selector's (`test_select`: *"The selector never caps that"*).

## 8. Measured on our stores (derived from data)

**Selector, this tree** (`measure_selector.py`, cache off; `head_62616e1b.txt`, `after_build.txt`):

| change | HEAD 62616e1b (test-select-4) | built (test-select-5) |
|---|---|---|
| `adaptive_apex/token_owner.py` | 14 of 1,430, whole [] | 1,433 of 1,433, whole [token_owner] |
| `adaptive_apex/__init__.py` | 1,430, whole | 1,433, whole (unchanged) |
| `tools/hooks/prompt_pointers.py` | 0, unreached | 3, incl. test_cl691 |
| `tools/hooks/session_start.py` | 23, test_cl691 absent | 28, test_cl691 present |

(1,430 -> 1,433 test files is this build's three new test files.) Boot set: `adaptive_apex/__init__.py`,
`token_owner.py`, `scripts/__init__.py`, `tests/__init__.py`. Below-root files: 92 (tools/fold_pending 81,
tools/hooks 11), 92 distinct stems, no clash. Index build, cache off: scan 42.8 s / index 1.1 s on HEAD, scan
39.2 s / index 1.1 s built (`timeit_idx`, one run each; scan time is load noise).

**T scope, live tree at 62616e1b, read-only** (`measure_t_scope.py`, `t_scope_live.txt`): for 8 open hands,
T's declared selection against the selection over declared ∪ the fold's changed non-bookkeeping paths:

| cluster | commits | declared | changed | T declared | T fold | unrun by T today |
|---|---|---|---|---|---|---|
| F128 | 7 | 1 | 8 | 1,315 | 1,315 | 0 |
| F98 | 17 | 2 | 24 | 1,430 (whole) | 1,430 | 0 |
| F48 | 195 | 1 | 237 | 556 | 1,320 | 764 |
| F170 | 195 | 2 | 241 | 294 | 1,321 | 1,027 |
| F94 | 106 | 1 | 115 | 1,315 | 1,318 | 3 |
| F255 | 131 | 2 | 146 | 44 | 1,319 | 1,275 |
| F268 | 13 | 4 | 27 | 118 | 121 | 3 |
| F22 | 4 | 5 | 8 | 548 | 548 | 0 |

5 of 8 hands leave tests unrun today (median of all 8: 3). The bookkeeping files alone select 499-526 test files
by closure, the same for every close: that is why they are read one step out. n = 8 hands, one tree, one day; the
row's 51-close census (A13) is the population figure and this sample agrees with its direction.

## 9. Simulation leg

**Simulation leg:** scripts/mc_f139_select_scope.py

R24 in the file. Every world builds a random tree on disk (a boot chain 1-4
deep with function-body imports, 2-6 plain modules, 1-4 hooks imported bare or not, 3-7 tests, a fold inside,
outside and in the bookkeeping set) and runs the SHIPPED `Index`/`select`/`t_scope` against the rule's words, and
HEAD's selector (`git show HEAD:...`) for non-regression (I4).

| run | worlds | I1 | I2 | I3 | I4 | verdict |
|---|---|---|---|---|---|---|
| fixed seeds 139, 20261222 | 150 each | 0 | 0 | 0 | 0 | GREEN (`artifacts/mc_f139_select_scope.json`) |
| fresh seed 77031 | 150 | 0 | 0 | 0 | 0 | GREEN (`artifacts/mc_f139_select_scope_fresh77031.json`) |
| `--plant-no-boot` | 60 | 152 | 0 | 0 | 0 | RED, I1 only |
| `--plant-no-below` | 60 | 0 | 91 | 0 | 0 | RED, I2 only |
| `--plant-declared-only` | 60 | 0 | 0 | 102 | 0 | RED, I3 only |

Each plant turns exactly its own invariant red (`gate_first.txt`). **Scenarios covered** (from the rows' own evidence,
no external source being used): a loaded file that is no dependency (I1, I2), a differential check against HEAD's
selector (I4), the row's planted hidden consumer (I3, and the row's own bar_completeness case is a plain closure edge the new input
reaches). Not covered: a name built at run time, which stays the selector's stated LIMIT.

## 10. Break-test

- **Reused holdout:** none; the gate's worlds are generated per seed, and the live measure is a read, not a fit.
- **Hindsight labels:** the oracle is the rows' wording, written before the gate ran.
- **Small N per cell:** live T measure n = 8 hands (stated); gate 150 worlds x 3 seeds, 220-380 checks per
  invariant per seed.
- **Uncounted trials:** one gate design, run healthy at 2 fixed seeds and 1 fresh, and each plant once at 60 worlds.
  The first build failed twice on my own errors (a CRLF doubling by `durable_replace.write_text` on CRLF text, and
  a parameter named `deep` shadowed by `direct_edges`' inner `deep()`); both were fixed before any measurement here.
- **Cost differences:** T cost rises to at most one suite on a wide fold (§5.1); index build unchanged (§8).
- **A settled ruling it re-opens:** none (§7: CL-554 ruled the builder's set and the nightly; T's scope was never
  ruled).
- **An existing module it duplicates:** none. `t_scope` reuses `close_range` (G's reader) and
  `role_cases.BOOKKEEPING`; `boot` reuses `import_time_edges`; `deep_names` extends `_names`.
- **Residue, named:** (i) a bookkeeping file's FUNCTION edit, undeclared, is read one step out, not by closure;
  (ii) the gate selector (`release_gates`) still leaves the root `__init__` out of gate closures, so a change to
  `token_owner.py` selects no gate on that account: the gates run in their own processes, which do run it; this
  build is the test selector's and that leg is a LEFTOVER; (iii) the cheap board-wide reading (`run_tests=False`,
  `static_tests=False`) does not read the fold, so its "N selected, NOT RUN" count is the claim's: it decides
  nothing (T reads NOT RUN) and is named in `verify`'s docstring.

**Agreement:** code and vault agree on all three gaps: the rows' figures reproduce on this tree, and the code's own
docstrings already promised the reach the build adds. The research leg holds one source read in full, the Python
Language Reference ch. 5, and it agrees on CL-1251 and CL-1252: a package's `__init__` runs on every submodule
import, and a top-level name is searched along `sys.path`. It says nothing on CL-1329, and the selection papers that
would are NOT USED (§6, requested through amos-assistant); that silence is the leg's disagreement, recorded. The one argument the other way (a measured subset at T) is weighed on our own figures in §6
and not taken.

## 11. Contract

These are register rows, not `fix_loop.py` queue rows (take and diagnose refuse them; the F128 lesson), so the
contract is stated here. **Goes quiet:** `select(['adaptive_apex/token_owner.py'])` whole-suite;
`select(['tools/hooks/prompt_pointers.py'])` non-empty; a close's T selecting from the fold's changed paths, its
detail naming those outside the claim. **Must not move:** every plain module's selection (gate I4, 0 breaches);
the verify-world tests (199 passed, §12). **By:** the next close of any cluster after this lands.

## 12. Plants and proof

Plants, written before the build and run on HEAD (`plants_on_head.txt`): 12 failed, 1 passed (the hook_b twin,
which holds on HEAD too). After the build: `tests/test_cl1251_boot_reach.py` 4/4,
`tests/test_cl1252_bare_below_root.py` 5/5, `tests/test_cl1329_t_reads_the_fold.py` 4/4; with the seven
verify-world test files, 199 passed. Blind read (step 16): required for the fix-loop queue's top quarter; these
register rows are not queue rows, and none was requested.

## 13. CL-1504: the gate selector's leg (added 2026-12-22, same session)

**Route.** Claim: `adaptive_apex/governance/import_graph.py` `gate_modules` ends `return {m for m in out if m != "adaptive_apex/__init__.py"}`, so no gate's closure holds the root `__init__` or what it runs at import. Step 5 (the store, this tree at e98dbba5): of 795 gates, 725 reach an `adaptive_apex/` file. A change to `token_owner.py` selects 0 gates, and so does a change to `adaptive_apex/__init__.py` itself, a second miss found while measuring. `git_env.py` selects 289. **Answered at step 5.**

**Differential.** (A) the gate index lacks the boot set. (B) every gate should be selected (whole-gates, like the test selector's whole suite). What separates them: a gate is its own process, and 70 of 795 never import the package, so they never run its `__init__`. (A) is exact; (B) over-selects 70. **A.**

**Gap.** Missing: the gate index has no notion of what the package runs at import. Today a change to the root `__init__` or `token_owner.py` is re-proven by no gate at check G or at the release gate. **Beyond the check:** the boot set is followed onward (anything the root `__init__` comes to import at import), the root marker itself becomes a selecting change, and a gate that never imports the package is left alone.

**Classification.** No money, order, universe, compliance, amendment, append-only rewrite, external send, or new number. Eng, no ruling, as logged.

**Pre-mortem.** A token_owner or root-`__init__` change now selects 725 gates, hours at a close. That is the honest cost of a change every gate process runs. Such changes are rare (token_owner landed once, F274 / CL-1049).

**Sources.** The Python Language Reference ch. 5 (§6, read in full): a submodule import runs its package's `__init__`. Nothing else is used.

**Measured** (`cl1504_after_build.txt`): token_owner 0 -> 725, root `__init__` 0 -> 725, git_env 289 -> 289 (unmoved). gate_index 37.1 s, one run.

**Plants** (`cl1504_plants_on_head.txt`): `tests/test_cl1504_gate_boot_reach.py`, 2 RED on HEAD and the twin green; 3/3 after.

**Simulation leg:** scripts/mc_f139_select_scope.py, with the new I5 (every boot module selects exactly the gates that import the package) and plant `--plant-no-gate-boot` (I5 only RED, 102 breaches at seed 5, 40 worlds; the other three plants still isolate theirs, `cl1504_gate_first.txt`). GREEN at seeds 139 and 20261222 and fresh 88117, 150 worlds each (`artifacts/mc_f139_select_scope_cl1504.json`, `artifacts/mc_f139_select_scope_cl1504_fresh88117.json`).

**Break-test.** Reused holdout, hindsight labels: none, as in §10. N: 361-393 I5 checks per seed. Uncounted trials: the first I5 run crashed on my own plant lambda (no `seeds` argument), fixed before any recorded run. Cost: above. Ruling re-opened: none. Duplicate: none (reuses `test_select.boot` with a `seeds` argument).

**Agreement:** code, our measurement and the one source agree. A gate that imports the package runs its `__init__`, and the index now says so. Nothing disagrees.

### Break test F139-SUITE-TIME-ONE-RUNNER#1
- attack the check's own claim :: `scripts/mc_f139_select_scope.py` with each of `--plant-no-boot`, `--plant-no-below`, `--plant-declared-only`, `--plant-no-gate-boot`. Each turns only its own invariant RED (`research/data/R-F139-close-scope/gate_first.txt`, `research/data/R-F139-close-scope/cl1504_gate_first.txt`)
- include files I did not write :: the real tree's `tests/test_cl691_session_routing.py` and `tools/hooks/prompt_pointers.py`, both A-session files, read by `tests/test_cl1252_bare_below_root.py::test_plant_prompt_pointers_selects_the_routing_test_on_this_tree`; and the live close queue's hands read by `research/data/R-F139-close-scope/measure_t_scope.py`
- vary the world size :: gate worlds of 1-4 boot modules, 2-6 plain modules, 1-4 hooks, 3-7 tests and 2-4 gates, 150 per seed (`artifacts/mc_f139_select_scope_cl1504.json`), against the real tree's 1,433 test files and 795 gates (`research/data/R-F139-close-scope/after_build.txt`, `research/data/R-F139-close-scope/cl1504_after_build.txt`)
- try the obvious fix and show it is wrong :: the obvious CL-1251 fix, adding the root `__init__` to `import_graph._parents`, is argued in section 2 (differential, gap B): it changes the gate selector's closures too and does not follow function-body imports. The obvious CL-1504 fix, selecting every gate, would over-select the 70 gates that never import the package (section 13). NOT PERFORMED as runs; argued from the measured counts
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --paths adaptive_apex/governance/test_select.py adaptive_apex/governance/handoff_check.py ... --run` (57 files, 885 passed, `research/data/R-F139-close-scope/focused_build.txt`), and for CL-1504 44 files, 624 passed (`research/data/R-F139-close-scope/cl1504_focused.txt`)
- reproduce on the unchanged code first :: commit 62616e1b (`research/data/R-F139-close-scope/head_62616e1b.txt`, `research/data/R-F139-close-scope/plants_on_head.txt`) and commit e98dbba5 for CL-1504 (`research/data/R-F139-close-scope/cl1504_plants_on_head.txt`)
- walk it on the AST, not on a string :: `adaptive_apex/governance/test_select.py` `import_time_edges` strips function bodies with `ast.NodeTransformer` (`_StripBodies`) before boot is followed, and `direct_edges` reads `ast.Import`/`ast.ImportFrom` nodes; a bare name inside a string literal is matched only by the existing `_BARE_PY` string arm
