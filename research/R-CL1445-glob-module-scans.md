# R-CL1445: the focused-set scanner finder misses a scan written as the `glob` module's function (F74-STANDING-REDS-UNOWNED)

- **Session:** A6, worktree wt-A6, 2026-12-14.
- **Row:** CL-1445 (K12, F74), measured and logged 2026-12-11 by A13 at wt-A13 on 0f3aba67 (vault `05-build/open-items.md` line 2040; benchmark `FAULT_CLASS["CL-1445"] = "K12"`). Eng, no ruling.
- **Read at:** HEAD 77635aaa (wt-A6 synced to the trunk 0d140b5d, plus this session's f0af9bb9 and the 1760 ledger act).

## Route (R4)

**The claim:** `tools/suite_time.py focused --scanners` never selects `tests/test_cl1065_readback_census.py` for a change in a folder that census reads, so a new held-out reader lands green in its own focused set and red in every later close.

**File and quote:** `adaptive_apex/governance/test_scanners.py`, the module docstring: *"A scan is a `.glob(PAT)` / `.rglob(PAT)` call with a literal pattern"* and *"What it does NOT see, stated: a scan by `os.walk`, `os.listdir` or `git ls-files` alone"*. The census reads `adaptive_apex/research/readback_census.py` line 179, `for p in sorted(glob.glob(os.path.join(root, pat))):`, with `pat` taken from line 43, `SCOPE = ("adaptive_apex/research/*.py", "adaptive_apex/prospecting/*.py", "scripts/loop_background.py")`.

**Step 1 (our own data): the claim survives.** Measured on this tree: `test_scanners.scanners([f], ".")` for `adaptive_apex/prospecting/maturation_legs.py`, `adaptive_apex/research/judge.py`, `scripts/loop_background.py` and `scripts/run_prospecting.py` returns 51, 51, 42 and 42 tests, and the census is in none of them. This reproduces A13's measurement on 0f3aba67.

**Step 2 (the failing thing's own docstring):** the finder states its limits, and the module form is not among them. This is not a declared gap. It is an unstated one. Clause (b): silence is not an explanation.

**Step 4 (who consumes the selection):** FIX_DRILL step 18's focused set, through `suite_time.py focused --scanners`, and `handoff_check`'s check T, through the same `scanners`. Both read only what `function_scans` returns.

**Step 6 (the record):** F283's 85ff6479 (`boundary_learning.py`, `maturation_legs.py`) and F331's bc1f2997 (`boundary_learning.py`, `vindication_arms.py`) each added a held-out reader in `adaptive_apex/prospecting/`. Each passed its own focused set, and the census went red on the working line: 6 failed and 10 passed at de561424 (the row's own measurement). A9's close hit the red. amos-assistant reproduced it.

**The step that answered:** step 2. The rule reads one syntactic form of a scan, and its stated limits do not mention the other.

## Differential

1. **The finder does not read the module form (`glob.glob` / `glob.iglob`).** Evidence for: the rule's `ast.Attribute` branch requires `c.args[0]` to be a string literal. In `glob.glob(os.path.join(root, pat))` the argument is a call, so the branch is never entered, whatever the receiver.
2. **The finder reads the call, but the census test does not reach `load` by a name the rule follows.** Evidence against: `tests/test_cl1065_readback_census.py` imports `readback_census as rc` and calls `rc.load(ROOT)`. `load` is in `_used_names` (the attribute `load`), and `readback_census` is a direct edge. With the module form read, the census is selected; the plant `test_plant_the_readback_census_is_selected_for_a_folder_it_reads` shows this.
3. **The folders are computed from data, which is a declared miss.** Evidence against: `SCOPE` is a module-level tuple of string literals, which `_module_constants` already reads.

Candidate 1 alone explains the measurement. 2 and 3 are excluded by the plant passing once only 1 is changed.

## Gap

**What is missing:** a reading of `glob.glob(...)` / `glob.iglob(...)` (any alias, or the function imported from `glob`) as a scan, with its pattern taken from the literal path pieces of its argument, or from the path strings its statement reads when the argument is a loop variable.

**What the system does today in its absence:** a test that scans a folder through the module function is never selected for a change in that folder. The red is found by the next session's close, which did not cause it. It is the same failure CL-677 and CL-980 closed for two other forms of scan.

## Classification

Not money, a venue order, the universe or compliance. Not a §51/§46.3 amendment, not an append-only rewrite, not an external send, and no new number in a decision path. Test selection is engineering tooling. **Eng, no ruling, builds directly.**

## Pre-mortem

Assume this fix failed in a month. Why?

1. **The rule over-selects and focused sets slow down.** Measured: 4 test files gain selections, and none is lost. `test_f21_governance_tooling.py` holds a 128 s test (`test_the_spec_register_gap_detector_still_names_a_planted_missing_ruling`) and now joins the focused set of every `adaptive_apex/health/*.py` change (136 files), because its `test_the_nightly_orphan_receipt_scope_reads_no_orphan` does read that folder. This is a correct selection that costs time; selection is by test file, not by node. Recorded here, not hidden. `GLOB_MODULE_RULE = False` reverts the rule in one word if the cost is judged too high.
2. **A pattern is read too narrowly and the miss persists.** For example, an f-string pattern or a folder computed from data. These are still unread and are stated in the docstring's dated addition. The nightly full run remains the backstop.
3. **A wildcard in a folder segment (`data/*/x.json`) is read wrong.** It is cut at the wildcard and read at any depth, which is a wider selection, never a narrower one.
4. **The index cache serves a stale reading.** Ruled out: `test_index_cache` keys every entry on the bytes of `test_scanners.py` (its `_READERS`), so this edit invalidates every cached scan.

## Sources, graded

The selector's literature is graded in research/R-F139-selector-reach.md §4a and research/R-CL980-scanner-package-folders.md. The rows below are carried from those notes with their scope, and one primary source is added.

| Grade | Source | Says | Use here |
|---|---|---|---|
| A | Legunsen, Hariri, Shi, Lu, Zhang & Marinov 2016, *An extensive study of static regression test selection in modern software evolution*, FSE (graded in R-F139 §4a) | **argues the other way:** static RTS was mostly safe, but missed tests whose dependencies were dynamic | static selection always has misses of this kind; widen the static rule where the dependency is visible (a literal, a module constant) and keep the nightly full run as the backstop |
| A | Zhu, Legunsen, Shi & Gligoric 2019, *A framework for checking regression test selection tools*, ICSE (graded in R-F139 §4a) | RTS tools ship safety bugs that only a differential check finds | the measurement below is that differential: old rule against new rule on every tracked file |
| A | Python docs, `glob.glob` (primary): pattern is a path specification; `**` with `recursive=True` matches any files and zero or more directories | the module function takes the whole path as its pattern, unlike `Path.glob`, which is relative to its receiver | the pattern's folder is its directory part, and `**` (or any folder wildcard) reads any depth |
| E | this note's measurement | below | the differential and the replay of the two historical builds |

## Reconciliation

- **Code** (what runs): `function_scans` reads the method form with a literal pattern only.
- **Vault / ledger** (what was ruled): CL-677 ruled that a close runs every test that scans a changed file's folder (FIX_DRILL's dated additions of 2026-11-13 and 2026-11-16 make the focused set what a build owes). Nothing ruled the module form out of scope.
- **Research:** the literature expects static selection to miss what it does not parse, and expects a differential check to find such misses.

**Where they disagree, and why:** the docstring lists the misses it accepts, and the module form is not among them. This is the **unbuilt-intent** cause: CL-677's intent reaches a census only if the census's own way of scanning is read. No ruling is re-opened.

## Measured on this tree

`research/data/R-CL1445/measure_rule.py` (output `measure_rule.json`): every tracked `.py` under `adaptive_apex/`, `scripts/` and `tools/` (2002 files) as the changed set, scanned with `GLOB_MODULE_RULE` off and on, index cache off.

- (test, path) pairs: 95,032 before, 97,195 after. **2,163 added, 0 lost.**
- Test files that scan anything: 72 before, 76 after. The four that gain are all real scans of the folders they now match:
  - `test_cl1065_readback_census.py` (194 paths): `readback_census.load`, `SCOPE`.
  - `test_cl1083_kept_kind_reading.py` (898): `glob.glob(os.path.join(REPO, "adaptive_apex", "**", "*.py"), recursive=True)`.
  - `test_cl1175_plant_launch.py` (935): `glob.glob(os.path.join(REPO, "scripts", "*.py"))`.
  - `test_f21_governance_tooling.py` (136): `glob.glob(str(REPO / "adaptive_apex/health/*.py"))` and `checkers/*.py`.
- **Replay of the two builds that turned the census red** (85ff6479, bc1f2997; their changed `.py` files `maturation_legs.py`, `boundary_learning.py`, `vindication_arms.py`): old rule, 51 tests and no census; new rule, 53 tests and the census included.
- The four newly selected files pass on this tree: 58 passed in 168 s, the slowest node 128 s (above).

**Simulation leg (planted run):** tests/test_cl1445_glob_module_scans.py

No figure, threshold or policy moves, so there is no Monte Carlo. The planted run is 3 plants, RED on 77635aaa, and 3 twins, green on both. The full differential above (every tracked file, both rules) replaces a sample.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** not applicable. No estimator, no trial and no cost.
- **A settled ruling it re-opens:** none. CL-677 and CL-980 are extended in their own direction. `--scanners` stays OFF by default, as ruled on 2026-11-16.
- **An existing module it duplicates:** none. Run on this tree, `tools/capability_inventory.py --check scanner` names 8 modules: this finder (`governance/test_scanners.py`), its cache (`test_index_cache.py`), its consumers (`handoff_check.py`, `tools/suite_time.py`), CL-980's gate (`scripts/mc_cl980_scanner_folders.py`), and three that only use the word (`health/spec_scope.py`, `runtime/cross_class.py`, `tools/r24_conformance.py`). `--check glob` names 47 modules that glob for their own purposes, and none of them selects tests. `test_select` reads imports and file-name strings, not scans. This build adds a branch to the one finder.
- **Could it select wrongly?** Only more widely. Each added pair was checked above against the test's own source. A lost pair would be a narrowing, and there are 0.

**Agreement:** code, ruling and research agree that a close should run the tests that scan a changed file's folder, and that a static finder misses what it does not parse. They disagree only on the docstring's silence. The record (two builds, six reds, a peer's close) shows the module form is a live miss, not an accepted one. The build reads it, and the nightly full run stays the backstop for what remains unread (`os.walk`, `os.listdir`, `git ls-files`, f-string and data-built patterns).

## What the mechanism does that the check does not require (R3)

The check (the row) names one census. The mechanism reads every module-form glob in every test and every directly imported function the test uses. That covers three more tests which scan folders the same way (`test_cl1083`, `test_cl1175`, `test_f21`), aliases (`import glob as _g`), `from glob import glob`, `iglob`, and `recursive=True`. It also states its remaining limits in the docstring, where the old ones were stated.
