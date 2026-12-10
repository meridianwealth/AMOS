# R-CL1396 — the census's writers died on a sys.path another test left behind

F200-MULTI-WRITER-APPEND-CENSUS / CL-1396. Session A15, worktree wt-A15,
2026-12-10. Built on 70ace5ca. No figure, threshold or policy moves; no ruling
is read or self-resolved.

## Route

**The claim, with its file and quote** (the register row, vault
`05-build/open-items.md` CL-1396, measured by A4 in wt-A4 over 0b5f87d4):
`tests/test_f200_append_census.py::test_open_append_and_append_line_serialise_across_processes`
is red under `-n 8` and green alone, every spawned child failing on
`from adaptive_apex.governance import append_census as ac` (line 22) with
`ModuleNotFoundError: No module named 'adaptive_apex.governance'`. The row
leaves one thing unmeasured: *"Which `adaptive_apex` the child resolves (a
package without `governance`) is unmeasured."*

Step 1 (our own data) answered, once it was measured: a sys.path spy over the
suite under `-n 8` (a pytest plugin that, after every test, recorded the first
sys.path entry holding `adaptive_apex/__init__.py`) logged 13 changes. Three of
them were a pytest tmp tree:

- after `tests/test_cl554_suite_time.py::test_the_self_test_reads_the_same_selector`
  (gw6): `...\popen-gw6\test_the_self_test_reads_the_s0`
- after `tests/test_component_check_scripts.py::test_module_selftest_runs_the_importing_tests_only`
  (gw5): `...\popen-gw5\test_module_selftest_runs_the_0`
- after `tests/test_component_check_scripts.py::test_module_selftest_reports_an_unimported_module_as_untested`
  (gw5): `...\popen-gw5\test_module_selftest_reports_a0`

Each is a planted tree with an `adaptive_apex/zone/thing.py` and no
`governance`. Step 2 (the failing thing's own docstring) names the writer:
`scripts/run_module_selftest.py` `tests_reaching` (line 69 at 70ace5ca), quoted:
`sys.path.insert(0, root)`, with no removal anywhere in the function. Both
tests call it in-process with `root` = their tmp tree.

Step 7 (external), the runtime's own source, which is primary:
`multiprocessing/spawn.py` (CPython 3.14, local install) builds the child's
preparation data with `sys_path=sys.path.copy()` (line 173) and the child sets
`sys.path = data['sys_path']` (line 229) before it unpickles its target. The
target `_writer` lives in the test module, so unpickling re-imports that module,
whose line 22 import then resolves `adaptive_apex` from the tmp tree.

## Differential

- **G1: a lock timeout or contention failure in `locked_append`.** Separated
  by the row's own traceback: the failure is at import, so no writer reaches
  `locked_append`. Ruled out.
- **G2: the child cannot find the repo at all** (cwd, PYTHONPATH scrubbed by
  the conftest's `git_env` scrub). Separated: the error is
  `No module named 'adaptive_apex.governance'`, not `'adaptive_apex'`. Some
  package was found, and it had no `governance`. Ruled out.
- **G3: an in-process caller leaves a foreign tree first on sys.path, and the
  spawned child inherits it.** Matched by the spy (three nodes, gw5 and gw6)
  and by the direct reproduction below. **The gap.**

A second contributor was found while the plant was built.
`tests/test_locked_append.py` inserts REPO at sys.path[0] when it is imported.
Whether a later import masks the leak therefore depends on import order. The
first P2 plant passed on HEAD because of this, and it explains why the fault
moved with load.

## Gap

What is missing, in two parts:

1. **A helper that restores what it borrows.** `tests_reaching` mutates its
   caller's sys.path for the rest of the process. Today, in an xdist worker,
   every later import that is not already cached, and every child spawned from
   that worker, resolves `adaptive_apex` from a deleted-or-planted tmp tree.
2. **Writers independent of their parent's interpreter state.** Both census
   tests (`test_f200_append_census.py` and `test_locked_append.py`) start
   `multiprocessing` children that inherit the parent's sys.path and re-import
   the test module. Today any peer's leak kills every writer, the census reads
   red, and cross-process serialisation is not exercised on that run.

What the mechanism does that the check does not require: restoring sys.path in
`tests_reaching` removes the leak for every consumer of that worker, not only
the census. The other spawn-and-import paths in the worker (any later
uncached import) stop seeing the planted tree. The subprocess writers hand the
repo in as argv and run `-I`, so they are immune to the parent's sys.path and
to a foreign PYTHONPATH, which the original row never exercised.

## Classification

Test harness and one script's in-process helper. Not money, a venue order, the
universe, compliance, a §51/§46.3 amendment, an append-only rewrite, an
external send, or a new number in a decision path. Inside the delegation
interval.

## Pre-mortem

*Assume this fix failed in a month. Why?*

- Another helper leaks a tmp tree onto sys.path. The census is now immune, but
  a different spawn-based test is not. Mitigation: the census no longer
  depends on the parent's sys.path. The general guard (a per-test sys.path
  leak check) is NOT built here. It would touch the shared conftest and red
  every function-level repo insert. It is named as a follow-up below rather
  than built on this row.
- `-I` drops a dependency that `adaptive_apex/__init__` needs from the user
  site. Measured: `locked_append` imports only the stdlib, and both census
  files pass under `-I` (19 passed).
- `stderr=PIPE` deadlocks on a large traceback. A writer prints nothing on
  success, and a traceback is far under the pipe buffer. `wait(timeout=120)`
  bounds it either way.

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | CPython 3.14 `Lib/multiprocessing/spawn.py`, lines 173 and 229 (local install) | the runtime's own source, which is what actually runs; the spawn child takes the parent's sys.path verbatim before it unpickles its target | spawn start method, the Windows default |
| A | Python docs, `multiprocessing`, "Contexts and start methods" | the runtime's own documentation; spawn "starts a fresh Python interpreter process", and the target must be importable in the child | same |
| B | The other way: pytest-xdist's model of worker isolation (NOT fetched this session; stated from its design and confirmed only by our spy, which saw the leak persist within gw5 across two tests) | the plugin's own maintainers, nothing sold; workers are separate processes, but state leaked within ONE worker persists across that worker's tests. Isolation is between workers, not between tests | explains why the leak appears only when the polluter and the census share a worker |

## Reconciliation

- **Code** (what runs): `tests_reaching` inserts and never removes. The census
  children inherit sys.path.
- **Vault** (what was ruled): CL-100's census is ruled to prove cross-process
  serialisation (`research/R-CL100-1-lock-every-append.md`). CL-1396's row says
  the census "measures the harness, not the locking" under xdist.
- **Research**: spawn copies sys.path by design, so the code behaved as the
  runtime specifies. The defect is the leak plus the test's dependence on
  inherited state, not multiprocessing.

The three agree on the cause. They disagreed only on the row's unmeasured
clause (which package), which our own measurement filled.

## Own measurement

Measured on this tree (wt-A15, 70ace5ca):

- Spy over the suite under `-n 8` (scratch plugin, log
  `cl1396/spy.jsonl`, 13 rows): the three polluting nodes named in Route. The
  run stopped at 46%, cut by the shell's 1500 s timeout, which is enough to
  name the writers.
- Direct reproduction: a foreign `adaptive_apex` (no `governance`)
  prepended after the census module is cached → spawned `_writer` exits 1 with
  the row's exact `ModuleNotFoundError`.
- Plants on HEAD 70ace5ca: P1 RED, P1-twin RED (on the repo root,
  `TS.select` also left site-packages inserted), P2 RED (`assert False` on the
  exit codes, children's `ModuleNotFoundError`), P2-twin GREEN.
- After the fix: `tests/test_cl1396_spawn_path_leak.py`,
  `tests/test_locked_append.py` and `tests/test_f200_append_census.py`,
  19 collected, 19 passed.

## Simulation

**Simulation leg (planted run):** tests/test_cl1396_spawn_path_leak.py

No mc_ gate owed. No figure, threshold or policy moves (drill step 13 applies "where a
figure, threshold or policy moves"). The plants are the two-way proof on the
same path.

## Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost
differences: n/a, because no estimate is made. A settled ruling it re-opens:
none. CL-100's census keeps its meaning and its N (4 writers × 150 rows, 600
pad, two by handle and two by line), so only the launcher changes. An existing
module it duplicates: `tools/capability_inventory.py --check sys.path` names
`governance/environment.py` and `runtime/process_identity.py`. Neither restores
sys.path or launches writers, so neither is duplicated.

## Follow-up (not built here)

A suite-wide sys.path leak guard: an autouse check that fails the test which
leaves a non-repo entry first. Not built because it lives in the shared
conftest and would red every function-level repo or scripts insert. Named for
the register if Hussain wants it.

**Agreement:** code, vault and research agree that the cause is an in-process
sys.path leak inherited by spawned children. They disagree on nothing. The
row's one unmeasured clause is now measured (the planted `adaptive_apex` of
`tests_reaching`'s callers).
