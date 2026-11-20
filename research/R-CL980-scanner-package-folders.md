# R-CL980: a module that arrives on the decline surface never meets the tripwire at its own close (F74-STANDING-REDS-UNOWNED)

- **Session:** A6, worktree wt-A6, 2026-11-20.
- **Row:** CL-980 (K12, F74), logged by amos-assistant from live-review batch 6 (vault 07b04a90, door lines 9f1417bf, needs no ruling).
- **Read at:** HEAD e058dd8a (the worktree synced to master at the start of this note).

## Route (R4)

**The claim:** `tests/test_decline_staleness.py` goes red in every session's suite when a module arrives in a watched folder, and no one owns the red.

**File and quote:** `tests/test_decline_staleness.py` line 28, `assert not d.drifted, d.summary()`. The red read on 2026-11-20 by live-review was *"THE GROUND THE SCENARIO DECLINES STAND ON HAS MOVED. ARRIVED (2): data_vendors/breadth_pit_feed.py, execution/postonly_probe_runner.py"*.

**Step 1 (our own data): answered for the symptom.** At e058dd8a the test passes, 8 of 8 (`py -3.14 -m pytest -p no:cacheprovider -q tests/test_decline_staleness.py`). Both arrivals were re-read after the row was logged: A7's 2da51155 (postonly_probe_runner.py, HARVEST NIL) and A11's 0f7c8e37 (breadth_pit_feed.py, HARVEST NIL). Before the sync, this tree (2b8a7885) still failed with both arrivals.

**Step 2 (the failing thing's own docstring):** *"It fails when a module arrives in `runtime/` or `execution/` after the scenario declines were last checked against them ... It asserts that nobody has looked since the ground moved."* So the test is working as designed. The defect is in who sees it go red, and when.

**Step 4 (who consumes the red):** the close's check T runs the closure set plus, since CL-677, every test that scans a changed file's folder (`adaptive_apex/governance/handoff_check.py` `SCANNER_RULE = True`, through `governance/test_scanners.py` `scanners`). Measured: `py -3.14 tools/suite_time.py select --base X~1 --head X` for the three arrival commits a20cfd60 (breadth_pit_feed.py), 690b0b60 and 4b6212a2 (postonly_probe_runner.py) selects `test_decline_staleness.py` 0 times. `focused --scanners` for `adaptive_apex/data_vendors/breadth_pit_feed.py` selects 50 test files, and the tripwire is not one of them. So the arriving session's own close never runs the tripwire, the red lands in every later session's suite, and the re-read is assigned by hand.

**Step 6 (the ledger and history):** the re-read has been done by a different, later session again and again. Examples from `git log -- adaptive_apex/scenarios/decline_staleness.py`: bb612fb6 (F74 / CL-316, prod-f7, eight modules), 55be3e47 (F33), c0672795 / a81ceff9 (F14 / CL-552), 3021bdb3 (F131), a9d4340b (F72 / CL-904), 2da51155 (A7) and 0f7c8e37 (A11). 175 `.py` files have been added to the three watched folders in history, 38 of them since 2026-10-01 (`git log --diff-filter=A` on `adaptive_apex/{runtime,execution,data_vendors}`).

**The step that answered:** step 4. The test works. The selection that should put the red in front of the arriving session does not reach it.

## Differential

- **G1 (taken): the folder-scanner selection cannot resolve a folder built at run time from a package-relative constant.** `test_scanners.function_scans` keeps a `.glob` only when a string in the same statement (or a module constant that statement reads) names a TOP-LEVEL repository folder. `decline_staleness.surface()` globs `PACKAGE / sub` for `sub in WATCHED`, where `WATCHED = ("runtime", "execution", "data_vendors")` are subfolders of `adaptive_apex/`, and the glob statement names none of them. Its docstring states this miss: *"a pattern or folder built at run time ... Each is a miss in the safe direction for the selection (the census still runs nightly)"*. Evidence that separates it from G2: replacing the rule in a prototype (`proto_measure.py`, below) selects the tripwire for a new file in all three folders and in no other folder.
- **G2 (rejected): the close does not run scanners at all.** Rejected: `SCANNER_RULE = True` in handoff_check.py, and CL-677's own census test (`test_git_env_census`) is selected by it today.
- **G3 (rejected as the gap, kept as context): no owner is ever named for a standing red.** That is F74's general mechanism, and other rows in this cluster carry it. For this test, though, the arrival has an owner in principle: the session whose commit added the module. The gap is that its close cannot see the red, not that no owner exists.
- **G4 (rejected): the tripwire is mis-designed and should re-record itself.** Its own docstring forbids that, and rightly: *"The fix is to re-read the declines, not to re-record the fingerprint."*

## Gap

**What is missing:** when a module arrives in a folder that a test scans through a package-relative, run-time folder (`PACKAGE / sub`), the close's folder-scanner selection does not select that test. The arriving session's own close never runs it.

**What the system does today in its absence:** the arrival lands green at its own close. The tripwire then goes red in every later session's suite and in the nightly or sealed run. The re-read becomes an unowned red until the assistant or a live-review routes it by hand to some session, as CL-980 itself was.

## Classification

Engineering. It touches no money, venue order, universe, compliance, §51 / §46.3 amendment, append-only rewrite or external send. It adds no NEW NUMBER to a decision path: it widens a test-selection rule that only ever adds tests to a close (the safe direction stated in `test_scanners`' docstring). Needs-a-ruling: no, as logged by amos-assistant (door lines 9f1417bf).

## Pre-mortem

Assume that a month from now the fix has failed. The likely reasons:

1. **A new tripwire scans by `os.listdir` or `os.walk`**, which the rule still does not read. This is stated, not fixed: the rule stays AST-based on `.glob` / `.rglob`.
2. **Over-selection makes closes slower,** and someone reverts it. Measured below: 10 tests added across 25 probe folders, none removed. The selection is cached by `test_index_cache`.
3. **A package-relative string that is not a folder argument** (say a word that happens to equal a subfolder name) selects a test spuriously. That is safe in direction, and bounded by the measurement.
4. **The arriving session sees the red at its own close and re-records the fingerprint without re-reading.** The tripwire's docstring and its failure message both say not to. This build does not police that; it only puts the red in front of the right session.
5. **`test_index_cache` serves stale scans** after the rule changes. It keys on the bytes of `test_scanners.py` (`_READERS`), so a change to the rule invalidates every entry.

## Sources, graded

The selector's earlier research is not repeated here: research/R-F139-selector-reach.md §4a and R-CL554 §1 already grade the regression-test-selection literature, and the rows below are carried from it with their scope.

| Grade | Source | Says | Use here |
|---|---|---|---|
| A | Legunsen, Hariri, Shi, Lu, Zhang & Marinov 2016, *An extensive study of static regression test selection in modern software evolution*, FSE (graded in R-F139 §4a) | **argues the other way:** class-level static RTS was mostly safe, but missed tests whose dependencies were dynamic | a static rule will always have misses of this kind, so the fix widens the static rule where the dependency is visible (a constant) and keeps the nightly full run as the backstop |
| A | Zhu, Legunsen, Shi & Gligoric 2019, *A framework for checking regression test selection tools*, ICSE (graded in R-F139 §4a) | RTS tools ship safety bugs that only a differential check finds | the gate below compares the old and new rules on the same probes and on 175 historical arrivals, rather than arguing |
| A | Python docs, `pathlib.Path.glob` (primary) | `glob` matches the pattern relative to the path it is called on | a folder built as `PACKAGE / sub` is the folder that is scanned, so resolving `sub` against the scanning module's own package is a faithful reading |
| E | this note's replay | pre-registered below | the gate |

## Reconciliation

- **Code** (what runs): `test_scanners` resolves top-level folders only, and its docstring names run-time folders as a known miss.
- **Vault / ledger** (what was ruled): CL-677 ruled that the close runs every test that scans a changed file's folder. It did not rule that run-time-built folders are out of scope. The miss was stated as safe in direction because the census still runs nightly.
- **Research:** the literature expects static selection to miss dynamic dependencies, and it expects a differential check to find such misses.

**Where they disagree, and why:** the docstring calls the miss *"safe in direction"*. For a census of the repository's own files, a red that waits for the nightly run is cheap. For a tripwire whose fix is a human re-read, the miss is not safe in practice. The red is seen first by a session that did not cause it, and the record above shows the re-read becoming somebody else's chore eight times or more. This is the unbuilt-intent cause: CL-677's intent ("what a close must run when a file lands in [a folder]") reaches this test only if run-time folders are read.

## Measured on this tree

Derived from data, on HEAD e058dd8a, by the prototype at `scripts/mc_cl980_scanner_folders.py` (the gate below; the scratch prototype it grew from measured the same thing):

- **Probe folders:** a new `zz_probe_new.py` in each of the 25 direct subfolders of `adaptive_apex/`.
- **Old rule:** 44 tests selected across the 25 probes. `test_decline_staleness.py` is selected for none.
- **New rule** (the glob's enclosing top-level function is read for strings naming a subfolder of `adaptive_apex/`, and only when the glob's own statement names no top-level folder): 54 tests selected. 10 tests are added and none is removed. `test_decline_staleness.py` is added for `runtime`, `execution` and `data_vendors`, and for no other folder.
- **The ten added:** test_backup (adaptive_apex/data), test_c3_reclassification (scenarios), test_cl615_continuity_spine (data, health), test_cl761_paper_book (health), test_decline_staleness (the three), test_fabric_ledger (prospecting), test_g1_cert (artifacts), test_health_detector_changes (health), test_protocol_lens (health), test_question_proof (health). Several of these are genuine package scans (test_fabric_ledger reads the whole prospecting package for clock reads; test_health_detector_changes reads health/). The rest are over-selection, which is safe in direction.

**Simulation leg:** scripts/mc_cl980_scanner_folders.py

The gate is pre-registered here, before the build:

- **S1 (the fault):** under the old rule, the tripwire is selected for none of the historical arrivals in its three folders. Under the new rule, it is selected for every one of the 175 that still sits in a watched folder in today's tree, and for every one that was removed since, read by path.
- **S2 (no loss):** no test the old rule selects for any probe is lost under the new rule.
- **S3 (bounded over-selection):** across the 25 probe folders, the new rule adds at most 20 test files. Chosen a priori: twice the 10 measured, so that any spurious growth beyond the measured case is seen.
- **S4 (synthetic worlds, seeded):** in N=200 random synthetic packages, each with 3 to 8 subfolders, a planted scanner module globs `PACKAGE / sub` over a constant naming k of them, and a planted test uses it by name. The new rule must select the test for a new file in exactly those k folders and in no other subfolder, a decoy folder included (precision and recall both 1.0). Plants: `--plant-old-rule` (S1 and S4 must fail) and `--plant-any-string` (every identifier string of the function counts, not only package subfolders, so S4's precision must fail). Fixed seeds 980 and 20261120, plus a fresh seed.

*(Correction made before any result was recorded, same session:)* the first draft also listed a `--plant-statement-only` plant. It was not built: it would have needed the rule's AST walk patched from outside, and `--plant-old-rule` already reverts the widening. The rule as built also differs from the scratch prototype in one way that the measurement above predates: a package folder is one that **holds a `.py` file** (`package_folders`, derived from the paths `test_index_cache.universe` digests, so cached scans stay sound). That drops `adaptive_apex/data` and `adaptive_apex/artifacts`, which hold no `.py`, so test_backup and test_g1_cert are no longer added. test_environment_pins is added (its function names `research`). The ten measured above therefore become the nine in the results.

## Results (gate as built, on e058dd8a synced to 157ba284 plus this build)

- **First run: a defect in the gate, found by its own plant and fixed before scoring.** `--plant-any-string` read **NOT CAUGHT**. The synthetic world held its decoy string in a different function (`check`) from the glob (`surface`), so no scope rule could ever read it, and the plant was vacuous. The decoy was moved into `surface`. No world size, criterion, ceiling or seed changed.
- **Clean, fixed seeds 980 and 20261120 plus fresh seed 1521606990: GREEN.**
  - S1 MET: 175 arrivals; the old rule selects the tripwire for 0 of them, the rule for 175.
  - S2 MET: no test lost.
  - S3 MET: 9 test files added across 25 probes (ceiling 20): test_c3_reclassification, test_cl615_continuity_spine, test_cl761_paper_book, test_decline_staleness, test_environment_pins, test_fabric_ledger, test_health_detector_changes, test_protocol_lens, test_question_proof.
  - S4 MET: seed 980 tp 518 fp 0 fn 0; seed 20261120 tp 566 fp 0 fn 0; seed 1521606990 tp 536 fp 0 fn 0.
- **`--plant-old-rule`: CAUGHT.** S1 FAILED (0 of 175) and S4 FAILED (fn 518 and 566).
- **`--plant-any-string`: CAUGHT.** S4 FAILED (fp 200 on each seed, one decoy per world).
- **Plants in the suite:** `tests/test_cl980_scanner_package_folders.py` has 3 plants and 4 twins. Against the base `test_scanners.py` (e058dd8a, loaded in place of the module) the 3 plants fail and the 4 twins pass. With the build, 7 pass.

## Break-test before adopting

- **Reused holdout:** none. The probes are the package's own folders, and the history replay is a census, not a fit.
- **Hindsight labels:** S1's label (the arrival should have selected the tripwire) is the test's own docstring scope (`WATCHED`), read at today's head. It was not chosen after seeing the result.
- **Small N per cell:** 175 historical arrivals and 200 synthetic worlds per seed. The ten-test over-selection is a census, not a sample.
- **Uncounted trials:** one prototype rule (the broad one, which counted every top-level string in the enclosing function) was measured and dropped. It added scans to 36 modules, many of them spurious (`data`, `config` strings in tests that glob `tmp_path`). It is stated here and was never adopted.
- **Cost differences:** none in money. In close time, at most 9 extra test files (measured) for a change in the affected folders. It is cached.
- **A settled ruling it re-opens:** CL-677's ruling is extended within its own stated intent, and nothing in it is reversed. It is not CL-554's closure-set ruling either: the closure set is untouched, and only the scanner leg widens.
- **An existing module it duplicates:** none. `test_scanners` is the one place this rule lives, and the build edits it; it adds no second selector.

**Agreement:** code, ruling and research agree that the close should run a test that scans a changed file's folder, and that static selection misses dynamic folders. They disagree only on whether this miss is "safe". The history shows it is not safe for a tripwire whose fix is a human act, so the build reads package-relative folders from the scanning function's own constants. The nightly full run stays the backstop for what remains unread (`os.listdir`, `os.walk`, folders computed from data).

## What the mechanism does that the check does not require (R3)

The check (the tripwire going green) needs only a re-read, and that is done (2da51155, 0f7c8e37). The mechanism goes further. It routes the NEXT arrival's red to the session that caused it, at that session's own close. It does this for every test that globs a package subfolder through a constant, not only this tripwire: test_fabric_ledger and test_health_detector_changes are selected by the same rule.
