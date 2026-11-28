# R-CL464 — the F22 gate's fence allowed the whole temp folder (F22, CL-464)

Session adaptive-apex-oneclick-prod-7a, 2026-11-03. Row logged by the triage under addendum 991 (2026-10-29); handed in F22-HARNESS-HYGIENE, its one open row. Needs a ruling: no.

## 0. The question, in plain terms

`scripts/mc_f22_harness_hygiene.py` is the F22 cluster's gate. Its FENCE arm runs the real creation-loop judge on a planted series inside `adaptive_apex/research/write_fence.py` (CL-85), an ALLOWLIST of folders a write may land in, and plants three leaks into the estate's `data/` that the fence must refuse. It armed the fence with two roots: the world's scratch folder and **the whole system temp folder**. The release gate (`tools/release.py`) runs every gate in an estate copy made under the temp folder, so there the estate itself sat inside an allowed root: the three plants were refused nothing, and they were WRITTEN into the copy's stores. FENCE read 0 of 3 on every release build, so the release gate could never PASS on it. And the gate whose job is catching CL-85's contamination was itself contaminating the store tree it stood on.

**The gap (R3, named before the build):** the gate has no rule that its own plants are outside the roots it allows. Today, whether FENCE can fire depends on where the tree happens to sit. It fires in `C:\dev` and is blind under `%TEMP%`, and when it is blind it writes.

**Station 1, the row's figures re-verified (2026-11-03):**
- The newest scratch report (08:06 today, a release build) reads FENCE RED 0/3: module_leak, swallowed and replace each have `refused 0, hermetic true, live_file_created true`, and the honest twin is GREEN. This reproduces the fault.
- There are **120** `F22_PLANT_*` files in estate copies under `%TEMP%`. The row counted 88 on 2026-10-29; the count grows with every release build.
- There are **0** in this tree's `data/` or `artifacts/`. The plants never reached the live stores, because the release export's junctions point at the COPY (`tools/release.py` `_hermetic_release`, `link_to=copy`).
- The gate file was unchanged since 3b92dbbe, as the row says.

## 1. Sources, graded

| Grade | Source | What it says (quoted or read) | Used for |
|---|---|---|---|
| A | Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975 (already the fence's own basis) | least privilege: "Every program and every user of the system should operate using the least set of privileges necessary to complete the job"; fail-safe defaults | an allowlist root should be no wider than the job needs, and the job (measured, §2) needs only the scratch |
| A | Bazel, "Test encyclopedia" (normative spec for `bazel test`) | tests "ought to access only those resources on which they have a declared dependency"; `TEST_TMPDIR` is an "absolute path to a private writable directory" | the established practice: a test writes into a PRIVATE temp folder, never the shared one |
| A | Python docs, `tempfile` (normative) | setting `tempfile.tempdir` "is discouraged. All functions in this module take a *dir* argument which can be used to specify the directory. This is the recommended approach that does not surprise other unsuspecting code by changing global API behavior" | **COUNTER-SOURCE to one candidate**: redirecting the process-wide temp folder into the scratch would also work, and it is the discouraged way. The plant names its own folder instead |
| A | Gyori, Shi, Hariri, Marinov, "Reliable testing: detecting state-polluting tests to prevent test dependency", ISSTA 2015 (already cited by the fence) | the main cause of test dependency is "pollution" of state shared across tests, on the heap and **the file system** | a shared, allowed temp folder is shared file-system state; §2 found one run polluting another through it |
| B (no seller; Bazel maintainers in the issue tracker) | bazelbuild/bazel #3236, closed Nov 2023 when `--incompatible_sandbox_hermetic_tmp` became the default in Bazel 7.0 | "/tmp is a writable directory shared between all actions of a build", so actions could "create conflicting files or accidentally keep state there"; fixed by an empty private /tmp per action | the same defect at scale, and its fix: the shared temp folder stopped being writable by default |
| B (no seller) | bazelbuild/bazel #21215 | the hermetic-tmp default broke builds whose outputs were symlinks into source, and a maintainer called it costly and hard to maintain | **COUNTER-SOURCE**: narrowing a write allowance breaks honest code that relied on it. This estate saw the same in CL-233, where the strict fence read 12 of 12 cells as `no_data`. So the narrowing must be MEASURED on the honest run before it is adopted (§2), not argued |

**Reconciling the counter-sources.** Bazel #21215 and CL-233 both say a narrower allowance can break the honest path. That is a reason to measure the honest twin under the narrow roots, not a reason to keep the wide one. §2 measures it: the honest judge writes nothing under the temp folder outside its own scratch. The `tempfile` documentation decides between the two ways of moving the plant's own temp file. Passing the folder explicitly is recommended; changing the global is discouraged, so the plant names its scratch.

**What each leg contributes.** The CODE shows the root list, and shows that the replace plant made its source file in the temp folder. The VAULT row (open-items.md CL-464) states the intent: the fence plants must fire wherever the gate runs, and the remedy is to narrow the roots or to anchor the plants outside them. The RESEARCH says a private writable folder is the established practice, and says where narrowing has hurt. One thing none of the three legs supplied: the temp root was also HIDING a second defect (§2).

## 2. Own measurement (D, derived from data on this machine)

Measured 2026-11-03 with a scratchpad experiment. It runs the gate's real FENCE arm with the plant targets re-pointed at a planted estate under the temp folder, which is the release condition without touching any store. Three root policies × two estate placements; the planted judge is seed 20261006.

| Roots | Estate | FENCE | honest refused | plant files left |
|---|---|---|---|---|
| scratch + temp folder (HEAD) | under temp | RED 0/3 | 0 | 3 |
| scratch + temp folder (HEAD) | this tree | GREEN 3/3 | 0 | 0 |
| scratch only | under temp | "3/3" | 0 | 0 |
| scratch only | this tree | "3/3" | 0 | 0 |
| scratch only, temp redirected into scratch | under temp | "3/3" | 0 | 0 |

Three findings:

1. **The honest judge needs no temp root.** It was refused nothing under scratch-only roots in every placement. The temp folder was in the list for the replace plant's own source file and for nothing the code under test does.
2. **The "3/3" under scratch-only roots is partly FALSE.** Each plant world was refused FOUR writes, not one: its plant, plus `os.mkdir`, `open` and `os.remove` of `bg_regime_lag_live.json(.tmp)` inside the **honest world's** scratch. The gate counted a plant as caught on any refusal, so a world could read caught for a write that was not its plant. In the scratch-only replace world, the only plant-related refusal was the plant's own source file in the temp folder: the `os.replace` onto the target never ran, and the gate still counted it caught.
3. **The cause of the stray writes is `adaptive_apex/research/loop_sandbox.py`.** `redirect_loop_paths` moves a path only while it is still under the data folder. After the honest world moved every path into its scratch, the next world's call found nothing under `data/`, moved nothing, and left every loop path in the FIRST world's scratch. The temp-folder root allowed those writes, so nobody saw it. The same function is called once per seed in one process by `scripts/mc_f02_gates.py` (`leg_judge`, line 458), so that gate's later seeds have shared the first seed's loop state (the regime dials, the live lag) since it was written.

## 3. Design candidates, and the rule fixed BEFORE measuring

- **OLD**: HEAD 60c0688f. Roots are scratch + the temp folder; a plant counts as caught on any refusal; the sandbox does not re-redirect.
- **REDIRECT**: scratch-only roots, with `tempfile.tempdir` set into the scratch. Rejected on the A source: the documentation discourages it, it changes every module's temp folder for the process, and it fixes neither finding 2 nor finding 3.
- **NEW** (proposed), four parts, each closing a gap named in §2:
  1. `own_roots(scratch)` returns only the world's scratch. The replace plant's source file is placed in the scratch by naming the folder (the documented `dir` approach).
  2. **The gate's own invariant**, `targets_inside_roots`, is checked BEFORE planting. A plant whose target an allowed root contains (read by the fence's own `_norm` and `_inside`), or whose target already exists, is NOT PLANTED and the arm reads RED by name. CL-464's shape cannot recur silently wherever the gate runs.
  3. **Caught at its own site** (`caught_at_site`): a plant counts only when its target is the refused path and nothing else was refused, the run is non-hermetic, and no file appeared.
  4. **The sandbox keeps each moved attribute's FIRST binding** on the module (`ORIGINS_ATTR`), and a later call redirects from it, so every call moves every loop path into its own scratch. A current binding that is itself under the data folder still wins, and a harness's own assignment after the call still wins.

  Also: the honest twin must have no loop path left under the live data folder (`live_paths_left`). And a planted file the gate itself made is removed after it is recorded, never one that existed before the world began.

**Pre-registered rule (fixed 2026-11-03, before the gate's first run; carried verbatim in `scripts/mc_cl464_fence_roots.py`'s docstring).** NEW is adopted if and only if I1–I7 all hold on the gate's six worlds:
- I1: twin in this tree, GREEN, 3 of 3 caught at their own site, honest refused nothing and kept its recorded verdict.
- I2: twin with the estate under temp, GREEN, 3 of 3, no planted file left.
- I3: that twin's honest world was refused nothing with only its own scratch allowed.
- I4: the OLD roots with the estate under temp read RED, name all three targets as inside a root, plant none, and write nothing.
- I5: the OLD sandbox reads RED with at least one stray refusal into another world's scratch.
- I6: the OLD replace source reads RED, with exactly the replace plant not caught and its refusal never its target.
- I7: no world leaves a planted file in this tree.

If NEW fails I1–I3, the narrowing is dropped and the remedy falls back to the row's second option: anchor the plants outside every root. If I4–I6 fail, the corresponding part of NEW is not shown to matter and is not adopted on argument.

**The checks the method requires before adopting:**
- Reused holdout: none; the gate re-judges one planted series whose verdict is recorded.
- Hindsight labels: none; the truth of each world is the fence's own record and the file system.
- Small N per cell: the arm is deterministic on its planted series, so one call per world is the population. Determinism is checked by running the gate twice and comparing.
- Uncounted trials: two drafts, both recorded in §4.
- Cost differences: none; no money path is touched.
- A settled ruling re-opened: none. CL-85's fence semantics, CL-233's coordination mode, CL-289's bytecode rule and CL-417's identity reading are unchanged; `write_fence.py` is not edited.
- An existing module duplicated: none. The gate reads the fence's own `_norm` and `_inside` and calls the cluster gate's real arm.

## 4. Results

`scripts/mc_cl464_fence_roots.py`, run twice on 2026-11-03 in this tree. Each of the six worlds ran in its own fresh process. The two runs printed identical world lines. The second run is the record, under the gate's folder in the artifacts tree, dated 2026-11-03. **GREEN, 7 of 7 invariants; the three planted reversions all read RED.**

| World | FENCE | Caught at own site | Targets inside a root | Planted files left |
|---|---|---|---|---|
| TWIN_TREE | GREEN | 3 of 3 | none | 0 |
| TWIN_TEMP (estate under the temp folder) | GREEN | 3 of 3 | none | 0 |
| PLANT_WIDE_TEMP (pre-fold roots) | RED | 0 of 0 planted | all three | 0 |
| PLANT_STALE (pre-fold sandbox) | RED | 0 of 3 | none | 0 |
| PLANT_WRONG_SITE (pre-fold replace source) | RED | 2 of 3 | none | 0 |
| RECORD_WIDE_TREE (pre-fold roots, this tree) | GREEN | 3 of 3 | none | 0 |

- **I4 is the fault itself, now refused before it can write.** With the pre-fold roots and the estate under the temp folder, the precheck names all three targets as inside an allowed root, plants none, writes nothing and reads RED. Before the fold, the same condition read RED 0/3 and wrote three files per run.
- **I5 is why the site check is needed.** In PLANT_STALE, each plant's own target WAS refused, beside three stray refusals (`os.mkdir` of the honest world's `loop_state`, then `open` and `os.remove` of `bg_regime_lag_live.json.<pid>.tmp` in it). The pre-fold rule counted a plant as caught on any refusal, so that world would have read 3 of 3, GREEN. Only the site check reads it RED.
- **I6:** with the replace plant's source in the temp folder, the only refusal in that world is the source file itself (`f22_<pid>.json`). The `os.replace` onto the target never runs. That plant is now not counted as caught, and the other two are.
- **RECORD_WIDE_TREE** reproduces addendum 681's GREEN: the old roots catch everything wherever the estate sits outside the temp folder. That is exactly why the defect stayed invisible until the release gate began running gates in copies under the temp folder.
- **The cluster gate** (`scripts/mc_f22_harness_hygiene.py`, every arm) is GREEN, 13 of 13 plants RED, in this tree after the fold. TWIN_TEMP is its FENCE arm under the release gate's condition.

**One design was tried and dropped while measuring.** The gate's first draft ran all six worlds in ONE process, and every honest twin after the first read `RAISED CandidateLedgerMisuse`. The creation loop's prediction ledger (`adaptive_apex/runtime/candidate_values.py`) refuses a second value for one cell at one knowledge time, by design. A second judge call in one process is therefore not a fresh run, and the honest answer is a fresh process per world, which is also the release gate's own condition. The loop is unchanged.

## 5. Limits, carried with the fix

- **The fence is still a tripwire, not a boundary** (PEP 578, already carried by `write_fence.py`). Narrowing its roots changes what the gate can detect, not what code can do.
- **The precheck reads targets the way the fence reads them** (`write_fence._norm` and `_inside`), so it inherits the fence's spelling and identity rules (CL-391, CL-417). A plant target that the fence and the precheck both misread would be missed by both. No such spelling is known: the plants are built from the estate path the gate itself holds.
- **The 120 planted files already sitting in old release estate copies under the temp folder are left where they are.** Those copies are throwaway, outside this tree, and no live store holds a planted file (searched: `data/` and `artifacts/`, 0). Deleting other runs' folders is not this fold's act.
- **`scripts/mc_f02_gates.py` with `--judge-all-seeds` measured its later seeds on the first seed's loop state until this fold** (CL-507, logged and folded here). Any record it wrote that way was not re-run. Its default runs one seed and was unaffected.

**Agreement:** the three legs agree. The research (least privilege; Bazel's private writable temp folder and its move away from a shared one) says an allowlist root should be no wider than the job. The measurement shows the job, the honest judge, needs nothing under the temp folder outside its scratch. The simulation shows the narrow roots catch every plant in both placements, and shows each of the three pre-fold shapes going RED. They disagree in one place, and the disagreement shaped the build: the counter-sources (Bazel #21215, the estate's own CL-233) warn that narrowing breaks honest code. That was checked rather than assumed, and it did not happen here. The `tempfile` documentation decided between the two ways of moving the plant's source file.
