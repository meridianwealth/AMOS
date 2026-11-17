# R-CL764 — the landed-tree import check reads its importer through a channel no import can close (F21-GOVERNANCE-TOOLING, CL-764)

Session A5, worktree wt-A5, 2026-11-17. Found while landing the CL-755 fold
(78c92fcf); logged through `tools/log_fault.py` as CL-764 (K01, F21).

## 1. Route (R4)

**The claim, with its file and quote.** The fold printed
`landed-tree imports (CL-533): UNMEASURED, 14 module(s), 2.5 s — the import
check ran past its 120 s budget; nothing refused`. A 2.5 s run cannot have run
past a 120 s budget.

1. Our own data: the line itself, which contradicts itself.
2. **The failing thing's own docstring answers:**
   `adaptive_apex/governance/landed_imports.py` `import_status` says it returns
   None "when it ran past the budget or printed no reading"; its caller `check`
   reports every None as "ran past its {budget_s} s budget". **Clause (a):
   two owners disagree about what None means, and that disagreement IS the
   finding.** The note names one cause where the docstring declares two.
3. Clause (c) applies to the rest: the declared gap ("a check that runs past
   BUDGET_S reads UNMEASURED and refuses nothing", the module docstring)
   explains the ABSENCE of a reading on a time-out. It places no bound on why a
   reading was absent here, and the measured 2.5 s says it was not a time-out.

## 2. Differential

- **G1: the machine was busy and the budget really was spent elsewhere.**
  Separated by the clock: `seconds=2.5`, and the replay below exits in 0.2 s.
- **G2: the importer died before printing.** Replayed: `export` + `targets` for
  `id_registry.py` at HEAD gives 14 modules; one isolated interpreter importing
  them exits 1 in 0.2 s, stdout empty, stderr ending
  `sys.stdout.write(...)` -> `ValueError: I/O operation on closed file.`
  **G2 holds.**
- **Which import closed it:** `scripts/mc_register_row_shape.py:49` and
  `scripts/measure_register_row_shape.py:45` both run
  `sys.stdout = io.TextIOWrapper(sys.stdout.buffer, ...)` at import. The
  second rebinding drops the last reference to the first wrapper; collecting
  it closes the buffer they share.

## 3. Gap (R3)

**Missing:** a reading channel that the code under test cannot close, and a
report that tells a dead importer from a slow one. **Today, in its absence:**
every landing whose reverse-import set reaches those two scripts (every fold
through `id_registry.py`) lands with no import check, printed as a time-out.

**What the mechanism does that the check does not require:** any imported
module may rebind, close or flood stdout and the reading still arrives (a
file named by path, opened after every import). A crash of the importer
itself (an `os._exit`, a segfault) is named with its exit code and stderr
tail, so the next blind spot of this kind shows its cause on the route's own
line instead of hiding behind "budget".

## 4. Classification

Governance tooling. No money, venue, universe, compliance, amendment,
append-only rewrite or external send. No new number: the 120 s budget is
unchanged. **Not changed, and a policy question:** a dead importer still
reads UNMEASURED and refuses nothing, as the module ruled for a time-out
(`research/R-F21-governance-tooling-ninth.md` §10, the CL-533 note). Whether a NO_READING should refuse is
a separate decision; it is surfaced, not taken.

## 5. Pre-mortem

- An imported module deletes or locks the temp file: the path is created by
  the parent and known to no import. Residual: an import that wipes the temp
  directory. That reads NO_READING with its cause, which is still better than
  a false "budget".
- The scripts' encoding changes when they are run: `reconfigure` keeps the
  same encoding and errors handler on the existing stream (Python's
  `TextIOWrapper.reconfigure`), and it runs only under `__main__`.
- The test's skip guard hides the defect: the first draft skipped on the
  word "budget", which is exactly the misreport. Measured: on HEAD the
  incident test SKIPPED instead of failing. The guard was rewritten to read
  the clock (`seconds >= 0.9 * BUDGET_S`); on HEAD the test now FAILS.

## 6. Research (graded)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Python docs, `io.TextIOWrapper` / `IOBase.__del__` (normative) | an IOBase object is closed when it is collected (`__del__` calls `close()`), and closing a wrapper closes its underlying buffer | the mechanism: the first wrapper's collection closes `sys.stdout.buffer` |
| A | Python docs, `TextIOWrapper.reconfigure` (3.7+) | changes encoding/errors of the existing stream in place | the scripts' fix, no new wrapper |
| B | the CL-533 note, `research/R-F21-governance-tooling-ninth.md` §10 (our own, a priori) | a slow check must never block a landing | AGAINST refusing on NO_READING in this build: kept UNMEASURED, surfaced as a policy question |

## 7. Reconciliation

Code: None conflates two causes. Vault (CL-533 row and module docstring):
UNMEASURED was ruled for a TIME-OUT only. Research: a collected wrapper closes
its buffer. They disagree because of an unbuilt intent: the docstring named the
second cause and no code ever told the two apart.

## 8. Measured on this tree

Replay at HEAD (after the CL-755 fold): 14 modules, the importer exits 1 in
0.2 s with the closed-file error. With the fix, the same set gives a reading
(`test_the_incident_set_reads_clean_on_this_tree`).

## 9. Simulation

No figure, threshold or policy moves (§4), so there is no `mc_` gate. The
plants are the simulation: two rebinders, a module that closes stdout beside a
genuinely broken import (still seen), a module that `os._exit`s (named, not
called a time-out), and the incident set on this tree.

## 10. Plants

`tests/test_cl764_importer_channel.py`, 6 tests: 5 RED on HEAD (78c92fcf's
`landed_imports.py` and the two scripts); the twin
`test_twin_ordinary_modules_read_ok` is GREEN on HEAD; 6/6 on the fix.

## 11. Break test

Reused holdout, hindsight labels and small N do not apply (no estimate). One
design, one alternative rejected (stdout through a dup'ed fd: an import can
still close the fd or write into it; a file path cannot be reached by a
module that does not know it). Cost: none. Settled ruling re-opened: none
(the time-out rule stands; the NO_READING policy is surfaced). Duplicates: none
(`capability_inventory --check importer` names `landed_imports.py` and `research/selection_overfit.py`; the latter uses the word for a module that imports another, and runs no importer).

**Agreement:** the code's docstring, the CL-533 ruling and the measurement
agree that a time-out and a dead importer are different facts. They disagree
on nothing about this build. The open question is whether NO_READING should
refuse.
