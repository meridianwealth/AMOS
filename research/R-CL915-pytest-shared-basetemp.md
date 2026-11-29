# R-CL915 — pytest's own temporary base is shared by every session (F244-PYTEST-SHARED-BASETEMP)

Session A15, worktree wt-A15, 2026-11-29. Row CL-915 (logged by A13, 2026-11-20). Cluster F244, dispatched
from batch B-9. Build base ac8dccde5.

## 1. Route (R4, in order)

**The claim, with its file and quote.** `adaptive_apex/governance/scratch.py`, `enter_suite`, before this
build: `environ.setdefault("PYTEST_DEBUG_TEMPROOT", str(base))`, with the docstring *"pytest's own base
stays where it was (`PYTEST_DEBUG_TEMPROOT`), so its retention of the last three runs is unchanged."*
Every pytest session in the estate that names no `--basetemp` therefore keeps pytest's numbered folders
in the one folder `%TEMP%\pytest-of-info`, and runs pytest's exit-time `cleanup_dead_symlinks` over it.

1. **Our own cached data.** The register row's own measurement (A13, 2026-11-20): `1011 passed`, exit 0,
   then `PermissionError: [WinError 5] Access is denied: '...\pytest-of-info\pytest-current'` from
   `cleanup_dead_symlinks` (`left_dir.unlink()`); with `--basetemp=C:/t/<own>` six runs ended clean.
   `research/SPLIT-gap-census.md` row 1h saw the same tail on two release gates.
2. **The failing thing's own docstring.** `_pytest/pathlib.py` (pytest 9.0.3, installed):
   `cleanup_dead_symlinks` iterates the base and unlinks every symlink whose target does not resolve.
   No exception handling.
3. **The provenance and its scope.** CL-664 (F161) chose to leave pytest's base shared, to keep pytest's
   three-run retention (`research/R-F161-temp-scratch-litter.md` §5 pre-mortem (iv)). Its scope was one
   session's retention. It did not measure what three runs mean when sixteen sessions share them.
4. **Who consumes the value.** Every pytest controller that loads the root `conftest.py`: the builder's
   `tools/suite_time.py` (`run_focused`, `run_baseline`), hand-typed runs, nested pytest runs inside
   tests. `sealed_suite.py` and the release gates name their own `--basetemp`, so they were not affected.
5. **The store that records what happened.** `%TEMP%\pytest-of-info` itself, read in §4 below.
6. **The ledger.** No ruling on pytest's base. CL-664's choice was an engineering pre-mortem item, not a
   ruling.

Step 5 answered. The claim SURVIVES, and its cause is not the one the row states (§4).

## 2. Differential

Two candidate gaps, and what separates them:

- **(G1) Concurrency.** The row's reading: two runs ending near each other race on `pytest-current`.
  It predicts that a lone run ends clean and that many concurrent runs on a clean shared base fail.
- **(G2) A poisoned shared entry.** An entry in the shared base that this user cannot remove. Every run's
  cleanup then fails on it, overlap or not. It predicts that a lone run fails and that concurrent runs on
  a CLEAN shared base end clean.

The separating evidence (§4, measured): a lone run fails, and 88 concurrent runs on a clean shared base
end clean. **G2 is what was measured. G1 is not refuted, but it was not reproduced.** Both have the
same gap underneath: a session's pytest base is a folder other sessions and processes write to.

## 3. Gap

**What is missing:** a pytest base that belongs to the session. **What the system does today without it:**
every session's pytest numbers its run in the one per-user folder. It points `pytest-current` there and
cleans other sessions' links at exit. One entry there that this user cannot remove ends every
ordinary run's output in a traceback below its passing counts, and a reader of the tail sees a failure.

## 4. Measured on this tree (2026-11-29)

- `%TEMP%\pytest-of-info` held `pytest-12625` … `pytest-12636` at 18:10Z, and `pytest-12648` by 18:4xZ.
  **Derived from data:** the three runs pytest keeps (12634, 12635, 12636) were made at 18:04:47, 18:05:23
  and 18:10:00. Under this estate's concurrency, "retention of the last three runs" spans about five
  minutes of ANY session's runs, so it is not the builder's own retention.
- `pytest-12625` is unreadable to this user (`ls`: Permission denied).
- `pytest-current` was created 2026-11-29 04:26:57. This user cannot read its target or its ACL
  (`os.readlink` raises `PermissionError: [WinError 5]`; `Get-Acl`: "Attempted to perform an unauthorized
  operation"). This user also cannot create a symlink at all (`os.symlink` raises `[WinError 1314] A
  required privilege is not held by the client`). So the link was made by a process holding a privilege
  ordinary sessions lack. **Which process is NOT identified.** No AMOS scheduled task ran at 04:26 (the
  nightly checker 02:30, backup 05:30), and the ACL refuses the read. This is recorded as unknown, not
  explained away (R4 clause (b)).
- **A lone plain run fails.** `py -3.14 -m pytest test_slowtmp.py` (one test, outside the repo, default
  base) printed its pass, then `PermissionError: [WinError 5] Access is denied: '...\pytest-of-info\
  pytest-current'` from `cleanup_dead_symlinks`, exit 0. No other run of mine was live.
- **Control arm: concurrency on a CLEAN shared base did not reproduce.** 24 runs (3 rounds × 8 at once)
  of the CL-915 tests, and 64 runs (4 rounds × 16 at once) of a test sleeping U(0, 3) s, all with
  `PYTEST_DEBUG_TEMPROOT` set to one fresh shared folder: **0 tracebacks in 88 runs**, every exit 0.
- **The fix, on the real shared base:** 24 runs (3 × 8 at once) with this build: 0 tracebacks, 24 × "5
  passed". None of them added a numbered folder to `pytest-of-info` (its newest entry was the same before
  and after them). The focused set (`tools/suite_time.py focused --run`, 35 passed) and
  `tests/test_backup.py` + `tests/test_cl664_scratch_root.py` under `-n 4` (42 passed) both ended on
  their summary line, with no traceback after it.

## 5. Classification

Test infrastructure: where pytest keeps its temporary files. No money, venue order, universe or
compliance; no §51 or §46.3 amendment; no append-only rewrite; no external send; no new number in a
decision path. **Inside the delegation interval: built, not parked.**

## 6. Pre-mortem — "it failed in a month: why?"

1. **A git test hit Windows' path limit** because the base is now deeper (`%TEMP%\as-XXXXXXXX\ptXXXXXXXX\
   pytest-of-info\pytest-0\...`, about 20 characters more). Checked: `tests/test_backup.py` (the estate's
   known path-limit trap) passed under xdist on the new base. The prefixes stay short (`as-`, `pt`).
2. **Someone needed a failed test's `tmp_path` after the run**, and the root is now removed at the end.
   Measured: the old retention already lost a run within about five minutes (§4). A run that wants its
   files names `--basetemp`, which the twin honours, or sets `PYTEST_DEBUG_TEMPROOT`, also honoured.
3. **A nested run that does not load this conftest** (a script with `--confcutdir` elsewhere) inherits
   the session's base and shares it with other such runs of the SAME session. That is narrower than
   before, and not zero. The estate's harnesses that launch nested runs name `--basetemp` already
   (`mc_f100_vault_readers`, `run_build_replay`, `run_ruled_behaviour`).
4. **A test calling `enter_suite` clobbered the live session's saved variables.** Before this build
   `_PRIOR` was one module dict, so the CL-664 twin test overwrote the controller's saved TEMP values.
   This build keys the saved values by root, so a test's call cannot touch the controller's.
5. **The poisoned entry's maker keeps making entries.** For runs loading this conftest that no longer
   matters, because their base is their own. A process that never loads it (a bare pytest outside the
   repo) still meets the entry. That is outside this row and is named in the hand-off.

## 7. Research, graded

| Grade | Source | What it says | What it does to the build |
|---|---|---|---|
| A | pytest documentation, "How to use temporary directories and files in tests" (docs.pytest.org/en/stable/how-to/tmp_path.html) | template *"{temproot}/pytest-of-{user}/pytest-{num}/{testname}/"*; temproot *"can be overridden by the PYTEST_DEBUG_TEMPROOT environment variable"*; *"By default, the last 3 temporary directories are kept"*; *"Concurrent invocations of the same test function are supported by configuring the base temporary directory ... to be unique for each concurrent run"*; a `--basetemp` directory *"will be cleared blindly before each test run"* (read in full 2026-11-29) | The base is made unique per session through the documented variable, without editing pytest. |
| A | pytest 9.0.3 source, installed (`_pytest/tmpdir.py` `getbasetemp`; `_pytest/pathlib.py` `cleanup_dead_symlinks`, `make_numbered_dir_with_cleanup`) | `temproot = Path(from_env or tempfile.gettempdir()).resolve()`; the cleanup unlinks dead symlinks with no exception handling; a given `--basetemp` is cleared each session and gets no numbering | The variable is read lazily, after the conftest import, so setting it in `enter_suite` takes effect. A shared fixed `--basetemp` would be worse (cleared by each run), so per-session folders it is. |
| B | pytest issue #11790 (github.com/pytest-dev/pytest/issues/11790), maintainer reply | concurrent pytest processes should always have different basetemp directories (tox across virtualenvs clashed on the shared folder) | Shapes the choice. A maintainer's view in a tracker, selling nothing, but not a measured study. |
| A | **The other way:** the same pytest page | the numbered folders are kept *"to aid in debugging"*, and the per-user folder exists for that retention | Taken seriously in §6 item 2. Measured, the retention under this estate's load is about five minutes of other sessions' runs, so what is lost is small. Both ways of keeping one's own files stay open (`--basetemp`, `PYTEST_DEBUG_TEMPROOT`). |
| C | CVE-2025-71176 (pytest's per-user temp folder and symlinks on a shared temp) | a shared per-user base on a multi-user temp folder is a known hazard | Not leaned on. It is the same family of fault, on POSIX. |

## 8. Reconciliation

- **Code:** `enter_suite` pinned pytest's base to the shared folder on purpose (CL-664).
- **Vault:** CL-915 names the gap as concurrency and the locus as `tools/suite_time.py`'s command lines.
- **Research:** pytest's own documentation and maintainer say concurrent runs need distinct bases.

**Where they disagree, and why.** The vault row's LOCUS is too narrow: `suite_time.py` is one consumer.
The shared base is set for every session in `scratch.enter_suite`, so a `--basetemp` added to
`suite_time.py` alone would leave hand-typed and nested runs as they were. The vault row's CAUSE is
incomplete (§2): the measured trigger is a poisoned shared entry, and concurrency was not reproduced.
CL-664's retention was an assumption checked against one session, and §4 measures it under sixteen.
**Reconciled:** fix it where the base is chosen, for every consumer. `tools/suite_time.py` needs no edit,
because its pytest loads the conftest. It stays in the claim as the row's named locus, unedited.

## 9. Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** none apply.
  No figure, threshold or policy moves.
- **A settled ruling it re-opens:** none. CL-664's retention choice was a pre-mortem item, not a ruling,
  and it is struck with a dated note where it was written (the `enter_suite` docstring and the conftest
  comment).
- **An existing module it duplicates:** none. It extends `scratch.enter_suite`, the one place every
  session's temp is chosen (`capability_inventory --check basetemp`: only `test_deadline.py`, which
  mentions basetemp in prose; `--check temproot`: none).

## 10. What the mechanism does that the check does not require (R3)

The row's check is "the builder's focused run ends without a traceback". The build also:
- gives HAND-TYPED and NESTED pytest runs their own base, each nested run its own folder, so no two
  pytest processes in the estate that load the conftest share numbered folders;
- removes pytest's base with the session's root, so the per-user folder stops growing;
- restores `PYTEST_DEBUG_TEMPROOT` at the session's end (before, it was set and never restored);
- keeps each session's saved variables per root, so a test calling `enter_suite` cannot clobber the live
  controller's (pre-mortem 4).

**Simulation leg (planted run):** tests/test_cl915_pytest_temproot.py

No figure, threshold or policy moves, so the leg is the planted run (CL-888). On HEAD (ac8dccde5) both
plants failed for their stated reasons ("two sessions share one pytest base"; "a nested run shares its
controller's pytest base"). The restore twin also failed there, because the variable was never restored.
On this build, 5 passed.

**Agreement:** the three legs agree that pytest's base must be the session's own: the documentation and
the maintainer (§7), the code (`enter_suite` is where every session's base is chosen) and our own
measurement (§4: the fix ended 24 concurrent runs, the focused set and an xdist run without a traceback).
They DISAGREE with the register row on cause: the row says concurrency, while our measurement found a
poisoned shared entry that fails even a lone run and did not reproduce concurrency in 88 runs. The fix
covers both, and the row's diagnosis is corrected in the addendum, not here alone.
