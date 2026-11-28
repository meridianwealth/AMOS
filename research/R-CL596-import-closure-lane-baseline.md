# R-CL596: the import-closure test subtracts what its environment injects, measured (built)

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-16. Register row: eng, no ruling.*

## Route

The claim: `tests/test_import_closure.py::test_every_registered_loop_watches_every_file_it_loads` fails in the sealed
hermetic lane only, with "loaded but not watched: suite_store_guard.py, pool_witness.py, write_fence.py". R4 step 2,
the owner's own docstring, answered: `adaptive_apex/governance/sealed_suite.py` `guard_source` says *"LIMITS, stated:
every guard module is still LOADED in every child, so an import-closure measurement inside a sealed lane sees them"*.

## Differential

(a) The loops really load the guard modules, and the daemon manager's watch set misses them: refuted. A bare child
of the same environment, which imports no loop, loads the same files. Outside the lane the bare child loads no
first-party file (measured: `[]`).
(b) The measurement counts the environment's injection as the loop's own load: supported.

## Gap

The test could not tell a file the loop loads from a file the interpreter's environment loads before the loop. So
the lane a promotion reads was RED, and a real unwatched load would hide among the three.

## Classification

Eng, no ruling (the register row). A test's measurement corrected, and its assertion is unchanged: every file the
loop loads must be watched.

## Pre-mortem

1. A loop genuinely starts loading `write_fence.py` and the walker misses it. In the sealed lane the baseline
   excuses it, but in the worktree and the live tree the baseline is empty, so the test still fails there. Those
   are the lanes every build and close run.
2. The bare child itself fails. The test asserts its return code, so a failure is loud.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Luo, Hariri, Eloussi & Marinov (2014), "An Empirical Analysis of Flaky Tests", FSE | Environment-dependent outcomes are a leading flaky-test cause; the fix is to isolate or measure the environment | The lane's environment changed the measured set |
| A (the other way) | Kim et al. (2021), FSE, on disabled tests | Quarantining or excusing tests is where failures get lost | Nothing is quarantined here: the excused set is measured each run, and it is empty outside the lane |

## Reconciliation

The code (the test), the owner's docstring (it states the limit) and the register row agree on the cause. The row
proposed reading `suite_store_guard`'s own declaration. A measured baseline is used instead because it also covers
`pool_witness` and `write_fence`, which no declaration lists, and any future injection.

## Measured

Measured on this tree: the bare child outside the lane loads `[]`. Plant: a `sitecustomize` on PYTHONPATH that loads
`adaptive_apex/research/write_fence.py` by path. HEAD's test fails under it ("loaded but not watched", every loop),
and the repaired test passes under it, in 34 s. Collected before and after: 8 and 8, all 8 passing.

## Simulation

No simulation: no figure, threshold or policy moves. The plant above is the mc-equivalent check.

**Agreement:** the docstring, the measurement and the register row agree on the cause. The only disagreement is
declaration against measurement, and measurement was chosen for the reason above.
