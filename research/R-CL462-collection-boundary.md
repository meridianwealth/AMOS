# R-CL462 — the F100 gate's pytest lists only folders it owns (CL-462)

Session A5, 2026-11-11, worktree wt-A5. Cluster F100-VAULT-READERS-UNPINNED,
row CL-462. Re-handed to A5 by amos-assistant on Hussain's paste at A5's
terminal (the board held it under prod-e0, which held no claims). The row's own
"Needs a ruling" cell reads *"no - the harness, not the criterion"*.

## 1. Route

**The defect claim, with its file and quote.** `scripts/mc_f100_vault_readers.py`
`_run`, before this build:

    subprocess.run([sys.executable, "-m", "pytest", *files, "-q", "-p", "no:cacheprovider",
                    "-n", str(workers), "--basetemp", ..., "--junitxml", str(out)], cwd=str(REPO), ...)

No `--confcutdir` is given. The claim: in some placements this collection
lists a folder other processes delete entries from, and it dies before any
test runs.

R4's steps, in order:

1. **Our own cached data.** `data/governance/gate_verdicts.jsonl`, the rows for
   this gate: 2 RED and 75 TIMEOUT from 2026-11-06 to 2026-11-11, and no GREEN.
   The vault row CL-462 carries four release builds, each with the single
   nameless key `::`.
2. **The gate's own docstring.** It describes the states and the plants. It says
   nothing about where pytest's collection walks.
3. **The provenance and its scope.** F118's repair e3d0fa7c (CL-562,
   2026-11-04) moved the probes beside the repository. Its own message says
   *"NOT measured to the end: stopped at 14000 s under load, so the prediction's
   I1 to I7 are unread on the repaired gate"*. Clause (c): a declared gap
   explains the absence of a measurement, never that the repair holds.
4. **Who consumes the value.** `tools/release.py` `_gate_body` and the close's
   check G read the gate's exit code through `release_gates.read_run`. A
   non-zero exit is RED, and exit 70 (`HARNESS_ERROR_RC`) is ERROR.
5. **What actually happened.** Step 1's verdicts: every run since the repair
   has hit the 900 s budget. Whether collection is now clean in each placement
   was never observed.
6. **The ledger.** Addendum 991 (the triage) and CL-562's row. Neither reads
   the repaired gate's collection in a placement where the repository's parent
   churns.

The steps return no explanation. By clause (b) the claim **survives**,
narrowed: the repair moved the listed folder from system temp to the
repository's parent, and nothing bounds what that parent holds.

## 2. Differential

Three candidate gaps, and the evidence that separates them:

- **D1. Collection lists a folder whose entries vanish.** pytest 9.0.3, read on
  this machine:
  - With no ini file, `confcutdir` defaults to `rootdir`
    (`_pytest/config/__init__.py:1555-1559`).
  - `rootdir` is the common ancestor of the invocation directory and every
    argument (`_pytest/config/findpaths.py` `get_common_ancestor`).
  - `Session.collect` walks every parent of each argument down from the
    confcutdir (`_pytest/main.py:912-914`) and lists each one (`Dir.collect`).
  - The prune then lstats every sibling that does not equal the wanted path
    (`samefile_nofollow`, `_pytest/pathlib.py:1058`, a Windows-only fallback).
    That raises FileNotFoundError on a vanished entry, which nothing catches.
    `scandir`'s own `_ignore_error` guards only `is_file()` and covers none of
    this.

  **Confirmed** by the deterministic plant (section 6) and by 5 of 5 real runs
  (section 5).
- **D2. Windows long paths (over 260 characters), pytest issue 8999's class.**
  **Separated:** the error names a vanished temp folder (`Temp/mcx-vcx4tt99`
  in the row). On the same export, at the same path lengths, the pinned argv
  collects 576 tests.
- **D3. A probe or test file that cannot import.** **Separated:** that would
  show as a per-module error key, not the session-level `::`. The probes
  collect in every pinned run.

## 3. Gap (R3)

**What is missing.**
- The gate does not bound which directories its pytest lists. The boundary is
  set implicitly by wherever the repository and its probes happen to sit.
- The gate also has no notion of a run that tested nothing.

**What the system does today in their absence.**
- Where the repository's parent churns, every state dies at collection:
  - system temp, in a release export placed directly there;
  - in the live tree, the worktrees' folder, where `wt-*` folders and other
    runs' probe folders come and go.
- The judge then reads I1 to I7 on one nameless FAIL key. The verdict is RED
  about no test at all, which hides any real CL-342 regression.

**What the mechanism does that the check does not require.**
- It pins the walk for every pytest the gate spawns, serial confirmations
  included, whatever the placement. The release check only ever exercised one
  placement.
- It makes the gate refuse to judge a run that tested nothing: no junit, the
  session-level case, or zero cases.

## 4. Classification

None of the delegation interval's STOP classes applies. There is no money, no
venue order, no universe or compliance change, and no §51 or §46.3 amendment:
I1 to I7 and P1 to P3 are byte-identical, and `judge` is untouched. Nothing
append-only is rewritten, nothing is sent externally, and no new number enters
a decision path.

The void-run exit reuses CL-449's ruled `HARNESS_ERROR_RC`, which reads ERROR
and still fails. It re-opens no ruling.

## 5. Own measurement

**Measured on this tree, 2026-11-11.** The commit was exported (git archive
of a383aeb7, plus this build's gate) directly under system temp, the worst
placement, with 123,168 entries there at the time. The gate's own 24 `FILES`
plus its two probes, written by its own `_probes` beside the export, were
collected with `--co`, five rounds, in two arms:

| arm | rounds | rc | collected | session error | seconds |
|---|---|---|---|---|---|
| pre-CL-462 argv (no confcutdir) | 5 | 2, 2, 2, 2, 2 | 0 | 5 of 5 | 41.0, 29.0, 28.8, 29.5, 28.1 |
| `_pytest_cmd` (confcutdir = repository) | 5 | 0, 0, 0, 0, 0 | 576 | 0 of 5 | 12.0, 9.5, 10.3, 10.5, 9.9 |

The old form reproduces CL-462's signature exactly: *"no tests collected, 1
error"*. The pinned form also lists about three times faster, because it
never lists temp at all.

Also measured, in a scratch layout: pinning `--rootdir` instead (the row's
first suggestion) gives the probes, which sit outside rootdir, an EMPTY junit
classname. `_file_of` would then map them to `tests/.py` and P1 could never
fire. **That is why rootdir is left alone and only confcutdir is pinned:** the
keys stay `repo.tests.test_x` and `mc_f100_probes_t.probes.test_f100_probe_routed`,
as before.

## 6. Simulation

The gate is `scripts/mc_cl462_collection_boundary.py`. Each world has one
level of the walk carrying 1 to 12 decoy directories, one of which, drawn at
random, is removed mid-collection: after the listing, before the prune's
lstat. Both arms run each world.

Pre-registered, before the first run:

- **G1:** the new arm survives every `parent` world.
- **G2:** the old arm dies in every `parent` world. This is the plant.
- **G3:** outside `parent`, the two arms agree world by world.
- **G4:** in the control worlds, both pass with identical keys.
- **G5:** every death reads VoidRun through the gate's own `_read_junit`.

| seed | worlds | parent: old died / new died | probe_folder | repo_top | tests | none | verdict |
|---|---|---|---|---|---|---|---|
| 462 (fixed) | 40 | 10/10, 0/10 | 8/8, 8/8 | 11/11, 11/11 | 6/6, 6/6 | 0/5, 0/5 | GREEN 5 of 5 |
| 20261111 (fresh) | 60 | 11/11, 0/11 | 14/14, 14/14 | 15/15, 15/15 | 15/15, 15/15 | 0/5, 0/5 | GREEN 5 of 5 |

**The residual is stated, not hidden.** A directory that vanishes inside the
repository's own top level, its `tests/`, or the gate's own probe folder still
kills collection in both arms.

- The probe folder is written only by the gate itself.
- In a release export the repository is private to that build.
- In the live tree the measured top-level and `tests/` directories are all
  checked-in or ignored folders that are not removed. Measured 2026-11-11 by
  listing them: `.claude .git .idea .ipynb_checkpoints .obsidian .pytest_cache
  .venv .vscode BTC_DATA __pycache__ adaptive_apex artifacts config data docs
  legacy legend logs research rsrch scripts secrets test-results tests tools`,
  and under `tests/`: `__pycache__ artifacts fixtures`.

The residual is closed only upstream: pytest would have to tolerate a vanished
sibling in the prune. See section 8, and the leftovers.

## 7. Research (graded)

| Grade | Source | Finding | Weight here |
|---|---|---|---|
| A | Gruber, Lukasczyk, Kroiß, Fraser, "An Empirical Study of Flaky Tests in Python", ICST 2021, pp. 148-158 (arXiv 2101.09077) | Of 7,571 flaky tests in 22,352 PyPI projects, 28% stem from test infrastructure problems, which the paper calls a previously undocumented cause. Detection by rerun needs about 170 reruns for 95% confidence | Infrastructure flakiness is a cause in its own right, fixed in the infrastructure, and rerunning does not settle it |
| A | Luo, Hariri, Eloussi, Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014 | Root causes include I/O and resource dependencies outside the test | Agrees with Gruber across languages, which is the replication |
| B | pytest maintainers' documentation, "Finding the rootdir" (docs.pytest.org, reference/customize). Open source; sells nothing | With no config file, rootdir is the common ancestor | Confirmed against the 9.0.3 source on this machine; the docs say nothing about confcutdir's default, and the source does |
| B | pytest issues 11895 and 12050 (maintainers' tracker) | The Windows `samefile` fallback in collection's prune was added for 8.3 short paths; 12050 narrowed it after it matched symlinked temp folders | This is the origin of the lstat that raises: the hazard arrived with a Windows path fix, not with our gate |
| B, argues the other way | Micco, "Flaky Tests at Google and How We Mitigate Them", Google Testing Blog, 2016-05-27. Self-published practitioner; promotes Google's CI practice | Almost 16% of Google's tests show some flakiness; mitigation by rerun and quarantine rather than per-test root-cause fixes | Read and rejected here. Our failure is deterministic (5 of 5), so a rerun would fail the same way, and Gruber's 170-rerun figure shows reruns cannot certify it anyway. The gate keeps its own serial confirmation only for flips, which is the one place rerun evidence belongs |

## 8. Reconciliation

- **Code (what runs).** Since F118 the probes sit beside the repository, and
  the walk lists that parent.
- **Vault (what was ruled).** The row proposes *"an explicit rootdir ... or
  placing the probes inside the export"*.
- **Research (what is known).** It locates the hazard in confcutdir's walk and
  the Windows prune.

They disagree in two places, each for a cause:

1. **Pinning rootdir.** This is an assumption the source overturns. rootdir is
   not what bounds the walk; confcutdir is, and it only defaults to rootdir.
   Pinning rootdir would also blind P1 (section 5).
2. **Probes inside the export.** This is an unbuilt intent with a cost the row
   did not name. In the live tree, probes inside the repository would be
   collected by a peer's `pytest tests/`, which would make the gate the
   vanishing entry in their walk.

The reconciled build pins confcutdir and leaves rootdir and the probes where
they are.

## 9. Break-test before adopting (the seven items)

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** none
  apply. No figure is fitted or selected. The worlds test a mechanism, and each
  cell is deterministic: 10 of 10 and 0 of 10 at the boundary.
- **Cost differences:** runtime falls, about 3x on collection in temp.
  Conftest loading is unchanged: confcutdir moves from the repository's parent
  to the repository, and no `conftest.py` exists above the repository.
  Measured: none in `C:/dev/AdaptiveApex`, and the temp exports carry none.
  The 2026-10-22 GREEN ran with rootdir `C:/`, under which the same conftests
  loaded.
- **A settled ruling it re-opens:** none. CL-449's exit 70 is reused as ruled.
  R-CL335-1 and the F100 rulings of addendum 845 govern what the tests read,
  which is untouched.
- **An existing module it duplicates:** none. `release_gates.HARNESS_ERROR_RC`
  is imported, not copied. `tools/capability_inventory.py --check confcutdir`
  finds no pinned-collection helper elsewhere.

## 10. Pre-mortem

*Assume this fix failed in a month: why?*

- **(a) CL-562's runtime.** The gate still cannot finish inside 900 s, so it
  keeps reading TIMEOUT and nobody ever sees I1 to I7. That is not this row's
  mechanism. It is owned by F118 / CL-562 under prod-21 and is named in the
  hand-off.
- **(b) A peer adds a pytest call to the gate outside `_pytest_cmd`.**
  `tests/test_mc_f100_harness.py` fails if the gate spells `"-m", "pytest"`
  more than once.
- **(c) A future pytest moves the walk again.** The plant and twin run real
  pytest, so they would show it.

## 11. Agreement

**Agreement:** the three legs agree on the mechanism and on the fix:
- the source (confcutdir bounds the walk; the Windows prune lstats siblings);
- the measurement (5 of 5 dead runs against 5 of 5 that collect 576 tests);
- the simulation (G1 to G5 GREEN, the plant firing in every parent world).

They **disagree** with the vault row's suggested remedy, for the reasons in
section 8. And no leg can read I1 to I7 on the repaired gate to the end, because
of CL-562's runtime. That is stated, not claimed.

## 12. Contract

- **Goes quiet:** a session-level collection error (`::`) in any F100 gate run.
- **Must not move:** the keys `_file_of` and `_node` parse; `judge`; I1 to I7;
  P1 to P3.
- **By:** the first release or close run of the gate after this build lands.
  A remaining non-GREEN reading should be TIMEOUT (CL-562), never a nameless RED.
