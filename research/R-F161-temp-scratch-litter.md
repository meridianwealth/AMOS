# R-F161 — scratch folders left in the system temp folder (CL-664)

Session A4, worktree wt-A4, 2026-11-13. Hand: F161-TEMP-SCRATCH-LITTER, dispatched
2026-11-13 from batch B-1; built on amos-assistant's word that the hold was F21's
ALONE claim, now ended, and that the tier order is a priority, not a block (bc799c88).

## 1. Route (R4)

**Claim (the row):** *"About 120,000 scratch folders that harnesses and gates made
under the user's temp folder are never removed"*, `conftest.py` named as the owner
(*"no suite-scoped temp root"*).

1. **Our data, measured 2026-11-13** on `C:\Users\info\AppData\Local\Temp`:
   **146,606 folders** (two days after the row's ~120,000), grouped by the
   `mkdtemp` suffix. The largest: `mc-hc-` 44,696, `mc-s28f-wt-` 28,406,
   `mc-git-promotion-` 14,261, `wt_test_` 6,897, `ask_unit_` 6,056,
   `mc-cl594-` 4,934, `kill-drill-` 4,079, `b368_` 3,865. New folders per day
   were 2,947 to 17,326 over the last ten days.
2. **The callers' own docstrings and code.** `tempfile`'s own docs: *"The user of
   mkdtemp() is responsible for deleting the temporary directory"*. Some callers
   never delete (`scripts/mc_health_visibility.py` makes `mc-hc-` three times and
   removes none). **The larger finding is the ones that DO delete:**
   `scripts/mc_s28f_worktree_tool.py` and `scripts/mc_git_promotion.py` call
   `shutil.rmtree(base, ignore_errors=True)`, and their folders survive anyway.
3. **Provenance and scope.** Python's `shutil` docs: *"If ignore_errors is true,
   errors resulting from failed removals will be ignored"*, and the documented
   example exists *"to remove a directory tree on Windows where some of the files
   have their read-only bit set"*. Git marks its object files read-only.
4. **Who consumes it.** Nothing reads the folders; that is the fault.
5. **The store.** Read inside surviving folders: an `mc-s28f-wt-` folder holds
   **10 files, all read-only, all under `.git/objects`**; `mc-git-promotion-`
   17 of 17 read-only; `mc-cl594-` 4 of 4; `shl_` 3 of 3; `wt_test_` 10 of 10.
   So the cleanup ran and **failed silently on read-only git objects**. In a random
   sample of 3,000 folders, **290 cannot even be listed by this session** (made by
   the elevated scheduled tasks), and 178 are empty.
6. **The ledger.** CL-661 fixed one driver (`f70_presample_`) and CL-566 one test's
   tempfile; no ruling covers the class.

**Outcome: LIVE and larger**, with two mechanisms, not one.

## 2. Differential

- **(A) Callers that never remove** (`mc-hc-`, `ask_unit_`, `b368_`, `hc_stage_`).
- **(B) Callers that remove with `ignore_errors=True`** and lose on Windows'
  read-only git objects (`mc-s28f-wt-`, `mc-git-promotion-`, `mc-cl594-`,
  `wt_test_`, `shl_`). The evidence that separates them is step 5's file list:
  B's leftovers are only read-only `.git/objects` files.
- **(C) The row's own reading: no suite-scoped root.** True and incomplete: the
  largest prefixes are GATES, not tests, run at every hour (00:00 to 04:00 holds
  only 16% to 19% of `mc-hc-`, `mc-s28f-wt-` and `mc-git-promotion-`), by closes,
  promotions and release builds through `release_gates.run_gates`, which no
  conftest reaches.

## 3. Gap (R3)

**Missing:** a scratch root owned by the run that makes it, removed by a removal
that clears read-only files and reports what it cannot remove; plus a sweep that
collects a root whose owner died.
**Today:** each of 203 `mkdtemp` sites in 151 files decides for itself, 166 sites
`rmtree(..., ignore_errors=True)` and are silent when they fail, and nothing
counts the folder.

**What the mechanism does that the check does not require:** the row asks that
folders stop accumulating. The build makes every child of a gate run, and every
test of a suite run, write its scratch under ONE root the run owns, whatever the
caller does or fails to do. So the 203 sites need no edit, a future site is covered
the day it is written, and a killed run's root is collected at the next start.

## 4. Classification

Not money, a venue order, the universe or compliance; no §51 or §46.3 amendment;
no append-only store is touched; no external send; no number in a decision path.
**One act is NOT taken by this build:** deleting the existing 146,606 folders. It
removes data the build did not create in this run, and is offered as a tool for
Hussain's word (section 9).

## 5. Pre-mortem

"It failed in a month": (i) a sweep removed a LIVE run's root, because liveness
was guessed (pid reuse); so a root is swept only when `process_alive` reads a
definite False from pid and create time, and None sweeps nothing. (ii) A gate
hard-coded the system temp path and bypassed the root; that caller still leaks,
and the sweep tool names it by prefix. (iii) The redirected temp lengthened paths
and a git test hit Windows' path limit (a known trap here: a deep `--basetemp`
made git tests fail "Filename too long"); so the root is one short folder directly
under the system temp. (iv) pytest's own retention of the last three runs was lost
because its base moved into the session root; so `PYTEST_DEBUG_TEMPROOT` keeps
pytest's base where it was.

## 6. Pre-registration of the gate (written before its first run)

`scripts/mc_cl664_scratch_root.py`. Each world spawns REAL child processes that
make scratch with `tempfile.mkdtemp` under the documented environment selection,
inside a fresh fake system temp. Per world: k ~ U{1..6} runs; each run spawns
c ~ U{1..4} children; each child makes m ~ U{0..5} folders, with probability 0.5
a read-only file inside (git's object mode), with probability 0.3 a nested child
of its own, and does no cleanup (callers of type A) or a silent
`ignore_errors` removal (type B), each with probability 0.5. With probability 0.2
a run is killed before its exit handler (a crashed owner); with probability 0.3
another run is LIVE while a later run starts and sweeps.

Invariants, every world:
- **I1 NOTHING LEFT:** after every run ends normally, the fake system temp holds
  no folder made by a child.
- **I2 LIVE IS SAFE:** no sweep removes a root whose owner is alive.
- **I3 DEAD IS COLLECTED:** a killed run's root is gone after the next run's start.
- **I4 READ-ONLY IS REMOVED:** no read-only file survives a removal.
- **I5 NEVER SILENT:** a removal that cannot finish returns what it left.

Plants, each must read RED: `--plant-ignore-errors` (removal by
`rmtree(ignore_errors=True)`: I4), `--plant-no-env` (the child not given the root:
I1), `--plant-sweep-live` (a sweep that ignores liveness: I2), `--plant-no-sweep`
(I3). Decision rule: adopt as built iff I1 to I5 hold on every world of the fixed
seeds and the fresh seed, and each plant fires.

## 7. Research (graded; quotes read from the primary pages on 2026-11-13)

| Grade | Source | What it says | What it does to the build |
|---|---|---|---|
| A | Python `shutil` documentation, `rmtree` | *"If ignore_errors is true, errors resulting from failed removals will be ignored"*; the documented example exists *"to remove a directory tree on Windows where some of the files have their read-only bit set. It uses the onexc callback to clear the readonly bit and reattempt the remove"* | `remove_tree` is that recipe, and it RETURNS what is left instead of ignoring it. The estate already carried the recipe twice in private (`vault_path._rmtree`, one gate); this is the shared one. |
| A | Python `tempfile` documentation | *"The user of mkdtemp() is responsible for deleting the temporary directory"*; `gettempdir` reads `TMPDIR`, then `TEMP`, then `TMP` | The child processes are pointed at the run's root through that documented order, so no call site changes. |
| A | **The other way:** the same `tempfile` page on the `tempdir` global | *"It can be set directly to override the selection process, but this is discouraged ... This is the recommended approach that does not surprise other unsuspecting code by changing global API behavior"* | Taken seriously, see below. |
| A | pytest documentation, "How to use temporary directories" | *"By default, the last 3 temporary directories are kept"*; the base is *"the system temporary directory as determined by tempfile.gettempdir()"*, overridable by `PYTEST_DEBUG_TEMPROOT` | pytest's own retention is bounded already; `enter_suite` keeps pytest's base where it was through `PYTEST_DEBUG_TEMPROOT`, so that retention is unchanged. |

**The other way, taken seriously.** The docs advise passing `dir=` at each call
rather than changing the process-wide default. For the GATE runner the build
follows that advice exactly: only the child's environment changes, which is the
documented selection order for a process that has not started yet, and nothing in
the runner's own process moves. For the SUITE the build does change the default,
at one moment, before any test runs, in the process that owns the run. The
alternative the docs recommend, `dir=` at each of 203 sites, is the per-caller
discipline whose absence produced 146,606 folders. The surprise the docs warn of
is bounded: a test that reads `gettempdir()` now gets the session's root, and one
test pins that (`test_this_suite_runs_inside_its_own_root`); the full suite is
the check that no other test depended on the system path.

## 8. Reconciliation

- **Code (what runs):** each caller decides; 166 removals swallow their errors.
- **Vault (what was ruled):** the row names `conftest.py` and "a suite-scoped temp
  root ... likely shape, not researched here".
- **Research (what is known):** the stdlib documents both the silent failure and
  its fix.

**Where they disagree, and why.** The vault's reading is an assumption the store
overturned: the largest prefixes are GATES (`mc-hc-`, `mc-s28f-wt-`,
`mc-git-promotion-`), made at every hour by closes, promotions and release
builds through `release_gates.run_gates`, which no conftest reaches. A suite-only
root would have left roughly 100,000 of the 146,606. And the row's "never
removed" is half true: the callers that removed did so with `ignore_errors`, and
the stdlib's own wording says why that is silent.

## 9. Measured on this tree (stores named)

- The system temp folder of this account, `C:\Users\info\AppData\Local\Temp`,
  on 2026-11-13: 146,606 folders (section 1). A sample of 3,000: 290 unreadable by
  this session, 178 empty, the rest holding what their caller left.
- One `scratch.sweep` over it costs 0.23 to 0.25 s (three runs), paid once per
  gate run; it shrinks with the backlog.
- A parallel run (`-n 4`) of this fold's tests plus `tests/test_worktrees.py` and
  `tests/test_shell_law.py` (112 tests, both of them long-time leakers of
  `wt_test_` and `shl_`): the temp folder held 147,699 entries before and after.

**Not done, by design:** the 146,606 existing folders are not removed by this
build. `tools/scratch_sweep.py --apply` removes them by named prefix and age, and
is offered for Hussain's word.

## 10. Simulation

`scripts/mc_cl664_scratch_root.py`, pre-registered in section 6. The SHIPPED
`release_gates._default_runner` and `scratch` module over real child processes.
**GREEN on seeds 20261113, 664, 7 and the fresh 1113, 12 worlds each, I1 to I5**,
with no world erroring; the record is under the gate's own folder in
`artifacts/`. Plants, each RED: `--plant-ignore-errors` (I4/I1), `--plant-no-env`
(I1), `--plant-sweep-live` (I2), `--plant-no-sweep` (I3). Scenarios the research
covers: read-only files (the shutil example), nested children inheriting the
environment (tempfile's order), a dead owner, a live owner. Missed: none of
those. What it does not cover: a folder made by an ELEVATED process, which this
account cannot remove; the runner that made it, elevated too, removes its own.

## 11. Break test (step 14)

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost
  differences: none applies; no strategy is judged and no figure enters a
  decision path.
- **A settled ruling it re-opens:** none. CL-566's per-test tempfile and CL-661's
  driver fix stand; F106's store guard covers `data/` and `artifacts/`, which the
  temp root is outside.
- **An existing module it duplicates:** `vault_path._rmtree` and the gate copy in
  `scripts/mc_cl244_release_model.py` carry the same recipe privately. They are
  left as they are (outside this diff) and named in LEFTOVERS. Pid liveness is
  `loop_record.process_alive`, reused, not rewritten.
- **Breaks found:** an orphaned gate child whose RUNNER died keeps running while
  the next run sweeps the dead runner's root; its scratch goes from under it. The
  orphan's result is discarded anyway (its runner is gone), so this is accepted
  and stated.

**Agreement:** the A sources, the measurement (two mechanisms, read-only git
objects the larger) and the simulation agree that one owned root plus a removal
that does not swallow errors bounds the litter whatever the caller does. **They
disagree** with the row's own suite-only reading, which the measurement overturns,
and the build follows the measurement.

### 9a. Tests (focused, under the rule of ledger 20690e1e)

Focused set: this fold's new tests, its gate and plants, and the tests one import
step from each changed file (`test_select.direct`): **411 collected, 411 passed**
(`-n 16`, 213 s). In the same window the system temp folder gained 109 entries;
none carry a prefix this set makes (they are `b368_`, `disp_test_`, `ask_unit_` and
others from peers' runs of files outside the set). The full closure (the whole
suite, since `conftest.py` changed) is the close's.
